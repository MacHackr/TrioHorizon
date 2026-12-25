import Foundation
import Testing
@testable import HorizonCore

@Suite("Bounded publication to a single serial reader")
struct HorizonMailboxTests {
    private let t0 = Date(timeIntervalSince1970: 1_800_000_000)

    @Test func arrivalBetweenTakeAndDisplaySchedulesAnotherTurn() {
        let mailbox = HorizonMailbox()
        #expect(mailbox.offer(HorizonFrame(run: 1, index: 0, event: .began(t0))))
        #expect(!mailbox.offer(HorizonSignal(.deviceStatus, at: t0)))
        let publishing = mailbox.take()

        // The reader is still presenting the old value.
        #expect(mailbox.offer(HorizonFrame(run: 1, index: 1, event: .failed(uncertain: false))))
        #expect(!mailbox.offer(HorizonSignal(.driverError, at: t0.addingTimeInterval(-1))))
        let next = mailbox.take()
        #expect(publishing.journal.records.first?.outcome == .inProgress)
        #expect(publishing.signals.recent.map(\.source) == [.deviceStatus])
        #expect(!publishing.signals.clockMovedBackwards)
        #expect(next.journal.records.first?.outcome == .calculationFailed)
        #expect(next.signals.recent.map(\.source) == [.driverError, .deviceStatus])
        #expect(next.signals.clockMovedBackwards)
    }

    @Test func concurrentReportsDoNotLoseAnUpdateOrRequireAnotherTicket() async {
        let mailbox = HorizonMailbox()
        let runs = UInt64(HorizonJournal.capacity)
        for id in 1 ... runs {
            let start = t0.addingTimeInterval(Double(id))
            #expect(mailbox.offer(HorizonFrame(run: id, index: 0, event: .began(start))) == (id == 1))
            #expect(!mailbox.offer(HorizonFrame(run: id, index: 1, event: .failed(uncertain: false))))
        }
        let first = mailbox.take()
        #expect(first.journal.records.allSatisfy { $0.mark == .pending })
        let tickets = await withTaskGroup(of: Bool.self, returning: Int.self) { tasks in
            for id in 1 ... runs {
                tasks.addTask {
                    let result: HorizonMark = id.isMultiple(of: 2) ? .noRow : .noCreation
                    return mailbox.offer(HorizonFrame(run: id, index: 2, event: .reported(result, readToWrite: .notRead, uncertain: false)))
                }
            }
            for source: HorizonSignal.Source in [.driverError, .deviceStatus] {
                tasks.addTask { mailbox.offer(HorizonSignal(source, at: Date(timeIntervalSince1970: 42))) }
            }
            var count = 0
            for await scheduled in tasks where scheduled { count += 1 }
            return count
        }
        #expect(tickets == 1)
        let received = mailbox.take()
        #expect(received.signals.recent.count == 2)
        #expect(received.journal.records.count == HorizonJournal.capacity)
        #expect(!received.journal.hasOmissions)
        for item in received.journal.records {
            #expect(item.mark == (item.id.isMultiple(of: 2) ? .noRow : .noCreation))
        }
    }

    @Test func everyPossibleSinglePauseKeepsTheFinalState() {
        let events: [HorizonEvent] = [
            .began(t0), .created, .calculationReady, .automatic, .selected(.same),
            .calling(.basal), .returned(.basal), .calling(.bolus), .failed(uncertain: true),
            .reported(.different, readToWrite: .different, uncertain: true)
        ]
        let stream = events.enumerated().map { HorizonFrame(run: 1, index: $0.offset, event: $0.element) }
        for start in stream.indices {
            for end in start ..< stream.count {
                let box = HorizonMailbox()
                var expected = HorizonJournal()
                for (i, event) in stream.enumerated() {
                    expected.receive(event)
                    #expect(box.offer(event) == (i <= start || i > end))
                    if i < start || i >= end { #expect(box.take().journal == expected) }
                }
            }
        }
    }
}
