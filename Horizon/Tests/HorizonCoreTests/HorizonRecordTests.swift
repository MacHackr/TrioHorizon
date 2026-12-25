import Foundation
import Testing
@testable import HorizonCore

private let start = Date(timeIntervalSince1970: 1_800_000_000)
private let begin: [HorizonEvent] = [.began(start)]
private let ready = begin + [.created, .calculationReady]
private let automatic = ready + [.automatic]
private let selected = automatic + [.selected(.same)]
private let basal = selected + [.calling(.basal), .returned(.basal)]
private let both = basal + [.calling(.bolus), .returned(.bolus), .finished(enacted: true)]

private func frames(_ events: [HorizonEvent], run: UInt64 = 1) -> [HorizonFrame] {
    events.enumerated().map { HorizonFrame(run: run, index: $0.offset, event: $0.element) }
}

private func project(_ stream: [HorizonFrame]) -> HorizonRecord {
    stream.reduce(into: HorizonRecord(id: 1)) { $0.receive($1) }
}

private func record(_ events: [HorizonEvent]) -> HorizonRecord { project(frames(events)) }

@Suite("Claims at the driver boundary")
struct HorizonRecordTests {
    @Test func noCallRequiresClosure() {
        for prefix in 1 ..< both.count {
            let item = record(Array(both.prefix(prefix)))
            #expect(item.outcome == .inProgress)
            #expect(item.basal != .notCalled && item.bolus != .notCalled)
        }
        let idle = record(selected + [.finished(enacted: true)])
        #expect(idle.outcome == .noCommand)
        #expect(idle.basal == .notCalled && idle.bolus == .notCalled)
        let awaiting = record(basal + [.calling(.bolus)])
        #expect(awaiting.basal == .returned && awaiting.bolus == .pending)
    }

    @Test func twoDistinctFailureLocations() {
        let first = record(selected + [.calling(.basal), .failed(uncertain: true)])
        let second = record(basal + [.calling(.bolus), .failed(uncertain: true)])
        #expect(first.outcome == .driverFailed && second.outcome == .driverFailed)
        #expect(first.hasUncertainReply && second.hasUncertainReply)
        #expect(first.basal == .uncertainDelivery && first.bolus == .notCalled)
        #expect(second.basal == .returned && second.bolus == .uncertainDelivery)
        let other = record(selected + [.calling(.bolus), .failed(uncertain: false)])
        #expect(other.basal == .notCalled && other.bolus == .error)
        #expect(!other.hasUncertainReply)
    }

    @Test func validEndings() {
        let cases: [([HorizonEvent], HorizonRecord.Outcome)] = [
            (begin + [.failed(uncertain: false)], .calculationFailed),
            (begin + [.created, .failed(uncertain: false)], .calculationFailed),
            (ready + [.finished(enacted: false)], .calculationOnly),
            (automatic + [.failed(uncertain: false)], .preparationFailed),
            (automatic + [.manual, .failed(uncertain: false)], .manual),
            (automatic + [.suspended, .finished(enacted: false)], .suspended),
            (both, .returned),
            (basal + [.finished(enacted: true)], .returned),
            (selected + [.calling(.bolus), .returned(.bolus), .finished(enacted: true)], .returned)
        ]
        for (events, expected) in cases {
            #expect(record(events).outcome == expected)
        }
    }

    @Test func gapsAndReorderingDoNotChangeIntoConfidentOutcomes() {
        let packets = frames(both)
        for index in 0 ..< packets.count - 1 {
            var damaged = packets
            damaged.remove(at: index)
            #expect(project(damaged).outcome == .incomplete)
            var reordered = packets
            reordered.swapAt(index, index + 1)
            #expect(project(reordered).outcome == .incomplete)
        }
        let prefix = project(Array(packets.dropLast()))
        #expect(prefix.outcome == .inProgress)
    }

    @Test func duplicatesAreIdempotentButConflictsInvalidate() {
        let packets = frames(both)
        #expect(project(packets + packets) == project(packets))
        for index in packets.indices {
            let conflict = HorizonFrame(run: 1, index: index, event: .manual)
            let invalid = project(packets + [conflict])
            #expect(invalid.outcome == .incomplete)
            #expect(invalid.basal == .unknown && invalid.bolus == .unknown)
        }
        let foreign = frames([.manual], run: 2)
        #expect(project(packets + foreign) == project(packets))
    }

    @Test func contradictionsAndNonfiniteTime() {
        let cases: [[HorizonEvent]] = [
            [.began(.init(timeIntervalSince1970: .infinity))],
            ready + [.finished(enacted: true)],
            automatic + [.selected(.notRead)],
            selected + [.returned(.basal)],
            selected + [.calling(.bolus), .returned(.basal)],
            basal + [.calling(.basal)],
            basal + [.failed(uncertain: true)],
            both + [.finished(enacted: true)],
            automatic + [.suspended, .finished(enacted: true)],
            ready + [.manual],
            selected + [.calling(.bolus), .finished(enacted: true)]
        ]
        for events in cases { #expect(record(events).outcome == .incomplete) }
    }

    @Test func missingOrDifferentRowIsNeverAnExactMatch() {
        for link in [HorizonLink.missing, .different] {
            let row = record(automatic + [.selected(link), .finished(enacted: true)])
            #expect(row.link == link)
            #expect(row.hasLinkProblem)
        }
        let failure = record(begin + [.created, .saveFailed, .calculationReady, .automatic, .selected(.different)])
        #expect(failure.saveFailed)
        #expect(failure.hasLinkProblem)
    }
}

@Suite("Bounded session")
struct HorizonJournalTests {
    @Test func newSuccessDoesNotResolvePriorUncertainty() {
        var history = HorizonJournal()
        let previous = frames(basal + [.calling(.bolus), .failed(uncertain: true)])
        let next = frames(selected + [.finished(enacted: true)], run: 2)
        for item in previous + next { history.receive(item) }
        #expect(history.records.map(\.outcome) == [.noCommand, .driverFailed])
        #expect(history.records[1].bolus == .uncertainDelivery)
        #expect(!history.hasOmissions)
        #expect(HorizonJournal().records.isEmpty)
    }

    @Test func gapsCapacityAndClockChanges() {
        var history = HorizonJournal()
        history.receive(.init(run: 1, index: 0, event: .began(start)))
        history.receive(.init(run: 3, index: 0, event: .began(start.addingTimeInterval(-3600))))
        #expect(history.clockMovedBackwards && history.hasOmissions)
        #expect(history.records.map(\.id) == [3, 1])
        #expect(history.records[1].outcome == .incomplete)
        for run in 4 ... UInt64(100) {
            for item in frames(both, run: run) { history.receive(item) }
        }
        let after = history
        for item in frames(both, run: 1) { history.receive(item) }
        #expect(history == after)
        #expect(history.records.count == HorizonJournal.capacity)
        #expect(history.records.first?.id == 100)
    }

    @Test func malformedFirstPacket() {
        var history = HorizonJournal()
        history.receive(.init(run: 0, index: 0, event: .began(start)))
        #expect(history.records.isEmpty && history.hasOmissions)
        history.receive(.init(run: 1, index: -1, event: .finished(enacted: true)))
        #expect(history.records.first?.outcome == .incomplete)
    }
}

@Suite("Attribution after releasing the loop guard")
struct HorizonReportTests {
    @Test func delayedReportAppearsOnItsOriginalRecordOnly() {
        var journal = HorizonJournal()
        let late = frames(both + [.reported(.different, readToWrite: .different, uncertain: false)]).last!
        for item in frames(both) + frames(both, run: 2) { journal.receive(item) }
        #expect(journal.records.map(\.mark) == [.pending, .pending])
        journal.receive(late)
        let updated = journal
        journal.receive(late)
        #expect(journal == updated)
        #expect(journal.records.map(\.id) == [2, 1])
        #expect(journal.records.map(\.mark) == [.pending, .different])
        #expect(journal.records[1].link == .same && journal.records[1].hasReportProblem)
        for run in 3 ... UInt64(HorizonJournal.capacity + 1) {
            for item in frames(both, run: run) { journal.receive(item) }
        }
        let evicted = journal
        journal.receive(late)
        #expect(journal == evicted && journal.hasOmissions)
    }

    @Test func copiedUUIDCannotHideRowSwitch() {
        let copy = record(both + [.reported(.same, readToWrite: .different, uncertain: false)])
        #expect(copy.outcome == .returned && copy.hasReportProblem)
        #expect(!copy.hasLinkProblem)
        let absent = record(begin + [.failed(uncertain: false), .reported(.noCreation, readToWrite: .notRead, uncertain: false)])
        #expect(absent.outcome == .calculationFailed && absent.hasReportProblem)
        #expect(absent.mark == .noCreation)
    }

    @Test func impossibleReportsAreRejected() {
        let early = HorizonEvent.reported(.same, readToWrite: .same, uncertain: false)
        let sequences: [[HorizonEvent]] = [
            ready + [early],
            both + [early, early],
            both + [.reported(.pending, readToWrite: .notRead, uncertain: false)],
            both + [.reported(.same, readToWrite: .notRead, uncertain: false)],
            both + [.reported(.noCreation, readToWrite: .same, uncertain: false)],
            both + [.reported(.failed, readToWrite: .different, uncertain: false)],
            begin + [.failed(uncertain: false), .reported(.same, readToWrite: .notRead, uncertain: false)]
        ]
        for sequence in sequences {
            let item = record(sequence)
            #expect(item.outcome == .incomplete)
            #expect(item.mark == .pending && item.readToWrite == .notRead)
            #expect(item.basal == .unknown && item.bolus == .unknown)
        }
    }
}
