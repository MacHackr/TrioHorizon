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
        let value = await recorder.begin(at: now).observe(uncertain: { _ in false }) {
            HorizonRun.current?.created(id)
            HorizonRun.current?.note(.calculationReady)
            HorizonRun.current?.note(.automatic)
            await Task.yield()
            HorizonRun.current?.selected(id)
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
            _ = try await recorder.begin(at: Date()).observe(uncertain: { $0 is Failure }) {
                throw failure
            }
            Issue.record("Observation swallowed an error")
        } catch {
            #expect(error as? Failure === failure)
        }
        #expect(spy.frames.last?.event == .failed(uncertain: true))
        #expect(HorizonRun.current == nil)
    }

    @Test func cancellationStillEscapes() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let task = Task {
            try await recorder.begin(at: Date()).observe(uncertain: { _ in false }) {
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
                    _ = await recorder.begin(at: Date()).observe(uncertain: { _ in false }) {
                        HorizonRun.current?.created(id)
                        await Task.yield()
                        HorizonRun.current?.note(.calculationReady)
                        HorizonRun.current?.note(.automatic)
                        HorizonRun.current?.selected(index.isMultiple(of: 2) ? id : UUID())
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
        _ = await recorder.begin(at: Date()).observe(uncertain: { _ in false }) {
            HorizonRun.current?.created(nil)
            HorizonRun.current?.selected(nil)
            return false
        }
        #expect(spy.frames.contains { $0.event == .selected(.missing) })
        #expect(spy.frames.last?.event == .finished(enacted: false))
    }
}

@Suite("Finalization scope")
struct HorizonFinalizationTests {
    @Test func rowReferencesDoNotEnterFramesOrOutliveFinalization() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let run = recorder.begin(at: Date())
        let id = UUID()
        weak var retained: NSObject?
        _ = await run.observe(uncertain: { _ in false }) {
            let key = NSObject()
            retained = key
            HorizonRun.current?.created(id)
            HorizonRun.current?.selected(id, objectID: key)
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
        #expect(spy.frames.last?.event == .reported(.same, readToWrite: .different))
        #expect(!String(reflecting: spy.frames).contains(id.uuidString))
    }

    @Test func finalizationMayOverlapNextCalculation() async {
        let spy = FrameSpy()
        let recorder = HorizonRecorder { spy.append($0) }
        let first = recorder.begin(at: Date())
        let id = UUID()
        _ = await first.observe(uncertain: { _ in false }) {
            HorizonRun.current?.created(id)
            HorizonRun.current?.selected(id, objectID: 1)
            return true
        }
        await first.observeReport {
            let second = recorder.begin(at: Date())
            _ = await second.observe(uncertain: { _ in false }) {
                #expect(HorizonRun.current === second && HorizonRun.reporting === first)
                HorizonRun.current?.created(UUID())
                return false
            }
            await second.observeReport {}
            HorizonRun.reporting?.saved(UUID(), objectID: 2)
        }
        #expect(spy.frames.suffix(2).map(\.run) == [2, 1])
        #expect(spy.frames.suffix(2).map(\.event) == [
            .reported(.notObserved, readToWrite: .notRead), .reported(.different, readToWrite: .different)
        ])
    }
}
