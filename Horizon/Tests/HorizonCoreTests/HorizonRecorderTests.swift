import Foundation
import Testing
@testable import HorizonCore

private final class FrameSpy: @unchecked Sendable {
    private let lock = NSLock()
    private var packets: [HorizonFrame] = []
    func append(_ packet: HorizonFrame) { lock.withLock { packets.append(packet) } }
    var frames: [HorizonFrame] { lock.withLock { packets } }
}

@Suite("Observation boundary")
struct HorizonRecorderTests {
    private final class Failure: Error {}

    @Test func forwardsReturnAndStripsIdentifiers() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let id = UUID()
        let now = Date()
        let value = await recorder.begin(at: now).observe(classify: { _ in .other }) {
            HorizonRun.current?.created(id)
            HorizonRun.current?.note(.calculationReady)
            HorizonRun.current?.note(.automatic)
            await Task.yield()
            HorizonRun.current?.selected(id)
            HorizonRun.current?.recordBranches(.init(basal: false, bolus: false))
            return true
        }
        #expect(value)
        #expect(HorizonRun.current == nil)
        #expect(spy.frames.map(\.event) == [
            .began(now), .created, .calculationReady, .automatic, .selected(.same), .finished(enacted: true)
        ])
        #expect(!String(reflecting: spy.frames).contains(id.uuidString))
    }

    @Test func thrownErrorIsTheSameInstance() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let failure = Failure()
        do {
            _ = try await recorder.begin(at: Date()).observe(classify: { $0 is Failure ? .uncertainDelivery : .other }) {
                throw failure
            }
            Issue.record("Observation swallowed an error")
        } catch {
            #expect(error as? Failure === failure)
        }
        #expect(spy.frames.last?.event == .unconfirmedCalls(uncertain: true))
        #expect(HorizonRun.current == nil)
    }

    @Test func missingSelectionCannotMakeAPumpFailureLookLikeNoCall() async {
        for kind in [HorizonFailure.other, .pump, .uncertainDelivery] {
            let spy = FrameSpy()
            let run = HorizonRecorder { spy.append($0) }.begin(at: Date())
            let failure = Failure()
            do {
                _ = try await run.observe(classify: { _ in kind }) {
                    run.created(UUID())
                    run.note(.calculationReady)
                    run.note(.automatic)
                    throw failure
                }
                Issue.record("Expected original failure")
            } catch { #expect(error as? Failure === failure) }
            #expect(spy.frames.count == 5)
            let record = spy.frames.reduce(into: HorizonRecord(id: 1)) { $0.receive($1) }
            if kind == .other {
                #expect(record.outcome == .preparationFailed)
                #expect(record.basal == .notCalled && record.bolus == .notCalled)
            } else {
                #expect(spy.frames.last?.event == .unconfirmedCalls(uncertain: kind == .uncertainDelivery))
                #expect(record.outcome == .incomplete)
                #expect(record.basal == .unknown && record.bolus == .unknown)
                #expect(record.hasUnverifiedSignal == (kind == .uncertainDelivery))
            }
        }
    }

    @Test func disagreementHasExactlyOneExitEvenOnRegularReturn() async {
        let spy = FrameSpy()
        let run = HorizonRecorder { spy.append($0) }.begin(at: Date())
        let id = UUID()
        let result = await run.observe(classify: { _ in .other }) {
            run.created(id)
            run.note(.calculationReady)
            run.note(.automatic)
            run.selected(id)
            run.recordBranches(.init(basal: true, bolus: false))
            return true
        }
        #expect(result)
        #expect(spy.frames.count == 6)
        #expect(spy.frames.last?.event == .unconfirmedCalls(uncertain: false))
        #expect(!spy.frames.contains { $0.event == .finished(enacted: true) })
    }

    @Test func cancellationStillEscapes() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let task = Task {
            try await recorder.begin(at: Date()).observe(classify: { _ in .other }) {
                withUnsafeCurrentTask { $0?.cancel() }
                try Task.checkCancellation()
                return true
            }
        }
        do {
            _ = try await task.value
            Issue.record("Cancellation was swallowed")
        } catch {
            #expect(error is CancellationError)
        }
        #expect(spy.frames.last?.event == .failed(uncertain: false))
    }

    @Test func parallelScopesDoNotShareRecordIDs() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        await withTaskGroup(of: Void.self) { tasks in
            for index in 0 ..< 128 {
                tasks.addTask {
                    let id = UUID()
                    _ = await recorder.begin(at: Date()).observe(classify: { _ in .other }) {
                        HorizonRun.current?.created(id)
                        await Task.yield()
                        HorizonRun.current?.note(.calculationReady)
                        HorizonRun.current?.note(.automatic)
                        HorizonRun.current?.selected(index.isMultiple(of: 2) ? id : UUID())
                        HorizonRun.current?.recordBranches(.init(basal: false, bolus: false))
                        return true
                    }
                }
            }
        }
        let groups = Dictionary(grouping: spy.frames, by: \.run)
        #expect(groups.count == 128)
        #expect(groups.values.allSatisfy { $0.map(\.index) == Array(0 ... 5) })
        #expect(spy.frames.filter { $0.event == .selected(.same) }.count == 64)
        #expect(spy.frames.filter { $0.event == .selected(.different) }.count == 64)
    }

    @Test func nilIDCannotMatchNilID() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        _ = await recorder.begin(at: Date()).observe(classify: { _ in .other }) {
            HorizonRun.current?.created(nil)
            HorizonRun.current?.selected(nil)
            return false
        }
        #expect(spy.frames.contains { $0.event == .selected(.missing) })
        #expect(spy.frames.last?.event == .finished(enacted: false))
    }

    @Test func automaticSuccessRequiresAnExactCallerCheck() async {
        let paths = [HorizonInvocations(), HorizonInvocations(basal: true),
                     HorizonInvocations(bolus: true), HorizonInvocations(basal: true, bolus: true)]
        for observed in paths {
            let marks: [Bool?] = [nil, false, true]
            let decisions = marks.flatMap { first in marks.map { HorizonBranches(basal: first, bolus: $0) } }
            for reported in decisions.map(Optional.some) + [nil] {
                for repeated in [false, true] {
                    let spy = FrameSpy()
                    let run = HorizonRecorder { spy.append($0) }.begin(at: Date())
                    let value = await run.observe(classify: { _ in .other }) {
                        let id = UUID()
                        run.created(id)
                        run.note(.calculationReady)
                        run.note(.automatic)
                        run.selected(id)
                        if observed.basal {
                            run.note(.calling(.basal))
                            run.note(.returned(.basal))
                        }
                        if observed.bolus {
                            run.note(.calling(.bolus))
                            run.note(.returned(.bolus))
                        }
                        if let reported {
                            run.recordBranches(reported)
                            if repeated { run.recordBranches(reported) }
                        }
                        return true
                    }
                    #expect(value)
                    let record = spy.frames.reduce(into: HorizonRecord(id: 1)) { $0.receive($1) }
                    if reported == HorizonBranches(basal: observed.basal, bolus: observed.bolus) && !repeated {
                        #expect(record.basal == (observed.basal ? .returned : .notCalled))
                        #expect(record.bolus == (observed.bolus ? .returned : .notCalled))
                    } else {
                        #expect(record.outcome == .incomplete)
                        #expect(record.basal == .unknown && record.bolus == .unknown)
                    }
                }
            }
        }
    }

    @Test func onlyTheFailingFirstCallLeavesTheSecondDecisionUnreached() async {
        let marks: [Bool?] = [nil, false, true]
        for expected in [HorizonBranches(basal: true, bolus: nil),
                         HorizonBranches(basal: false, bolus: true),
                         HorizonBranches(basal: true, bolus: true)] {
            let failed: HorizonCommand = expected.bolus == nil ? .basal : .bolus
            for first in marks {
                for second in marks {
                    let reported = HorizonBranches(basal: first, bolus: second)
                    let spy = FrameSpy()
                    let run = HorizonRecorder { spy.append($0) }.begin(at: Date())
                    let failure = Failure()
                    do {
                        _ = try await run.observe(classify: { _ in .uncertainDelivery }) {
                            let id = UUID()
                            run.created(id)
                            run.note(.calculationReady)
                            run.note(.automatic)
                            run.selected(id)
                            defer { run.recordBranches(reported) }
                            if expected.basal == true && failed == .bolus {
                                run.note(.calling(.basal))
                                run.note(.returned(.basal))
                            }
                            run.note(.calling(failed))
                            run.recordFailure(failed)
                            throw failure
                        }
                        Issue.record("Expected original failure")
                    } catch { #expect(error as? Failure === failure) }
                    let record = spy.frames.reduce(into: HorizonRecord(id: 1)) { $0.receive($1) }
                    if reported == expected {
                        #expect(record.reply(to: failed) == .uncertainDelivery)
                        #expect(record.outcome == .driverFailed)
                    } else {
                        #expect(record.hasUnverifiedSignal)
                        #expect(record.basal == .unknown && record.bolus == .unknown)
                    }
                }
            }
        }
    }

    @Test func hiddenTransitionCannotMoveAnUncertainErrorToTheFirstCall() async {
        let spy = FrameSpy()
        let run = HorizonRecorder { spy.append($0) }.begin(at: Date())
        let failure = Failure()
        do {
            _ = try await run.observe(classify: { _ in .uncertainDelivery }) {
                let id = UUID()
                run.created(id)
                run.note(.calculationReady)
                run.note(.automatic)
                run.selected(id)
                run.note(.calling(.basal))
                // Omit both the first return and the second entry, before frame numbers exist.
                defer { run.recordBranches(.init(basal: true, bolus: true)) }
                throw failure
            }
            Issue.record("The original error was not forwarded")
        } catch {
            #expect(error as? Failure === failure)
        }
        let record = spy.frames.reduce(into: HorizonRecord(id: 1)) { $0.receive($1) }
        #expect(record.outcome == .incomplete && record.hasUnverifiedSignal)
        #expect(record.basal == .unknown && record.bolus == .unknown)
        #expect(!record.hasUncertainReply)
    }

    @Test func errorAttributionRequiresOneMatchingWitness() async {
        let witnesses: [[HorizonCommand]] = [
            [], [.basal], [.bolus], [.basal, .basal], [.bolus, .bolus], [.basal, .bolus], [.bolus, .basal]
        ]
        for last in HorizonCommand.allCases {
            for sites in witnesses {
                for uncertain in [false, true] {
                    let spy = FrameSpy()
                    let run = HorizonRecorder { spy.append($0) }.begin(at: Date())
                    let failure = Failure()
                    do {
                        _ = try await run.observe(classify: { _ in uncertain ? .uncertainDelivery : .pump }) {
                            let id = UUID()
                            run.created(id)
                            run.note(.calculationReady)
                            run.note(.automatic)
                            run.selected(id)
                            run.note(.calling(last))
                            let captured = HorizonRun.current
                            await Task.detached {
                                #expect(HorizonRun.current == nil)
                                for site in sites { captured?.recordFailure(site) }
                            }.value
                            run.recordBranches(.init(basal: last == .basal, bolus: last == .bolus ? true : nil))
                            throw failure
                        }
                        Issue.record("Expected original failure")
                    } catch {
                        #expect(error as? Failure === failure)
                    }
                    let record = spy.frames.reduce(into: HorizonRecord(id: 1)) { $0.receive($1) }
                    if sites == [last] {
                        #expect(record.outcome == .driverFailed)
                        #expect(record.reply(to: last) == (uncertain ? .uncertainDelivery : .error))
                    } else {
                        #expect(record.outcome == .incomplete)
                        #expect(record.hasUnverifiedSignal == uncertain)
                        #expect(record.basal == .unknown && record.bolus == .unknown)
                    }
                }
            }
        }
    }

    @Test func aNonDriverErrorAfterSelectionCannotBeAssignedToACall() async {
        let spy = FrameSpy()
        let run = HorizonRecorder { spy.append($0) }.begin(at: Date())
        do {
            _ = try await run.observe(classify: { _ in .uncertainDelivery }) {
                let id = UUID()
                run.created(id)
                run.note(.calculationReady)
                run.note(.automatic)
                run.selected(id)
                run.note(.calling(.basal))
                run.note(.returned(.basal))
                run.recordBranches(.init(basal: true, bolus: false))
                throw Failure()
            }
            Issue.record("Expected an error after the call")
        } catch { #expect(error is Failure) }
        let record = spy.frames.reduce(into: HorizonRecord(id: 1)) { $0.receive($1) }
        #expect(record.outcome == .incomplete && record.hasUnverifiedSignal)
        #expect(record.basal == .unknown && record.bolus == .unknown)
    }

    @Test func aLateWitnessCannotCrossRunsOrRewriteThePublishedResult() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let first = recorder.begin(at: Date())
        for index in 1 ... 3 {
            let run = index == 1 ? first : recorder.begin(at: Date())
            let result = await run.observe(classify: { _ in .other }) {
                let id = UUID()
                run.created(id)
                run.note(.calculationReady)
                run.note(.automatic)
                run.selected(id)
                run.note(.calling(.bolus))
                if index == 2 { first.recordFailure(.bolus) }
                if index == 3 { run.recordFailure(.bolus) }
                run.note(.returned(.bolus))
                run.recordBranches(.init(basal: false, bolus: true))
                return true
            }
            #expect(result)
        }
        let records = (1 ... 3).map { number in
            spy.frames.reduce(into: HorizonRecord(id: UInt64(number))) { $0.receive($1) }
        }
        #expect(records.map(\.outcome) == [.returned, .returned, .incomplete])
        #expect(records.map(\.bolus) == [.returned, .returned, .unknown])
    }
}

@Suite("Finalization scope")
struct HorizonFinalizationTests {
    @Test func aLateIndicationRemainsInTheCorrectRun() async {
        struct Failure: Error {}
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let first = recorder.begin(at: Date())
        let id = UUID()
        do {
            _ = try await first.observe(classify: { _ in .uncertainDelivery }) {
                first.created(id)
                first.note(.calculationReady)
                first.note(.automatic)
                first.selected(id, objectID: 1)
                first.note(.calling(.basal))
                first.recordFailure(.basal)
                first.recordBranches(.init(basal: true, bolus: nil))
                throw Failure()
            }
        } catch { #expect(error is Failure) }
        await first.observeReport {
            let second = recorder.begin(at: Date())
            _ = await second.observe(classify: { _ in .other }) {
                second.created(UUID())
                second.note(.calculationReady)
                return false
            }
            await second.observeReport {}
            first.saved(id, objectID: 1)
        }
        #expect(spy.frames.count == 13)
        #expect(spy.frames.last?.event == .reported(.same, readToWrite: .same, uncertain: true))
        var journal = HorizonJournal()
        for frame in spy.frames where frame.event != .failed(uncertain: true) { journal.receive(frame) }
        #expect(journal.records.map(\.id) == [2, 1])
        #expect(journal.records.map(\.hasUnverifiedSignal) == [false, true])
        #expect(journal.records[0].outcome == .calculationOnly)
        #expect(journal.records[1].outcome == .incomplete)
        #expect(journal.records[1].basal == .unknown)
        #expect(HorizonOverview(journal).earlierNotice == .unverifiedSignal)
    }

    @Test func anUnobservedOrContradictoryExitCannotGainAnAttribution() {
        let prefix: [HorizonEvent] = [
            .began(Date()), .created, .calculationReady, .automatic, .selected(.same), .calling(.basal)
        ]
        for exit in [HorizonEvent.failed(uncertain: true), .failed(uncertain: false), nil] {
            for repeated in [false, true] {
                let report = HorizonEvent.reported(.same, readToWrite: .same, uncertain: repeated)
                let sequence = prefix + [exit, report].compactMap { $0 }
                var record = HorizonRecord(id: 1)
                for (i, event) in sequence.enumerated() {
                    record.receive(.init(run: 1, index: i, event: event))
                }
                if exit == .failed(uncertain: repeated) {
                    #expect(record.outcome == .driverFailed)
                    #expect(record.hasUncertainReply == repeated)
                } else {
                    #expect(record.basal == .unknown && record.bolus == .unknown)
                    #expect(record.outcome == .incomplete)
                    #expect(record.hasUnverifiedSignal == (repeated || exit == .failed(uncertain: true)))
                }
            }
        }
    }

    @Test func rowReferencesDoNotEnterFramesOrOutliveFinalization() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let run = recorder.begin(at: Date())
        let id = UUID()
        weak var retained: NSObject?
        _ = await run.observe(classify: { _ in .other }) {
            let key = NSObject()
            retained = key
            HorizonRun.current?.created(id)
            HorizonRun.current?.selected(id, objectID: key)
            HorizonRun.current?.recordBranches(.init(basal: false, bolus: false))
            return true
        }
        #expect(retained != nil)
        #expect(HorizonRun.current == nil)
        await run.observeReport {
            #expect(HorizonRun.reporting === run)
            await Task.yield()
            HorizonRun.reporting?.saved(id, objectID: NSObject())
        }
        #expect(retained == nil)
        #expect(HorizonRun.reporting == nil)
        #expect(spy.frames.last?.event == .reported(.same, readToWrite: .different, uncertain: false))
        #expect(!String(reflecting: spy.frames).contains(id.uuidString))
    }

    @Test func finalizationMayOverlapNextCalculation() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let first = recorder.begin(at: Date())
        let id = UUID()
        _ = await first.observe(classify: { _ in .other }) {
            HorizonRun.current?.created(id)
            HorizonRun.current?.selected(id, objectID: 1)
            HorizonRun.current?.recordBranches(.init(basal: false, bolus: false))
            return true
        }
        await first.observeReport {
            let second = recorder.begin(at: Date())
            _ = await second.observe(classify: { _ in .other }) {
                #expect(HorizonRun.current === second && HorizonRun.reporting === first)
                HorizonRun.current?.created(UUID())
                return false
            }
            await second.observeReport {}
            HorizonRun.reporting?.saved(UUID(), objectID: 2)
        }
        #expect(spy.frames.suffix(2).map(\.run) == [2, 1])
        #expect(spy.frames.suffix(2).map(\.event) == [
            .reported(.notObserved, readToWrite: .notRead, uncertain: false), .reported(.different, readToWrite: .different, uncertain: false)
        ])
    }
}
