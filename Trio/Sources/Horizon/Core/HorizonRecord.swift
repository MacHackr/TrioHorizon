#if TRIO_HORIZON
import Foundation

/// One admitted loop. Identifiers are session counters, never patient or pump identifiers.
enum HorizonCommand: String, CaseIterable, Sendable {
    case basal, bolus
}

enum HorizonLink: String, Sendable {
    case notRead, same, different, missing
}

/// What was observed at reportEnacted, a second lookup after execution.
enum HorizonMark: String, Sendable {
    case pending, notObserved, noRow, failed, unchanged
    case same, different, missingID, noCreation
}

/// "Returned" means the *driver call* returned without an error. There is deliberately no "delivered".
enum HorizonReply: String, Sendable {
    case unknown, pending, notCalled, returned, error, uncertainDelivery
}

enum HorizonEvent: Equatable, Sendable {
    case began(Date)
    case created
    case saveFailed
    case calculationReady
    case automatic
    case suspended
    case manual
    case selected(HorizonLink)
    case calling(HorizonCommand)
    case returned(HorizonCommand)
    case unconfirmedCalls(uncertain: Bool)
    case finished(enacted: Bool)
    case failed(uncertain: Bool)
    case reported(HorizonMark, readToWrite: HorizonLink, uncertain: Bool)
}

struct HorizonFrame: Equatable, Sendable {
    let run: UInt64
    let index: Int
    let event: HorizonEvent
}

struct HorizonRecord: Identifiable, Equatable, Sendable {
    enum Outcome: String, Sendable {
        case inProgress, incomplete
        case calculationOnly, suspended, manual, noCommand, returned
        case calculationFailed, preparationFailed, driverFailed
    }

    private enum Phase: Equatable, Sendable {
        case initial, calculating, created, ready, automatic, paused, manual, selected
        case waiting(HorizonCommand), basalReturned, bolusReturned, ended
    }

    let id: UInt64
    private(set) var startedAt: Date?
    private(set) var outcome: Outcome = .inProgress
    private(set) var saveFailed = false
    private(set) var link: HorizonLink = .notRead
    private(set) var mark: HorizonMark = .pending
    private(set) var readToWrite: HorizonLink = .notRead
    private(set) var basal: HorizonReply = .unknown
    private(set) var bolus: HorizonReply = .unknown
    private var phase: Phase = .initial
    private var events: [HorizonEvent] = []
    private var receivedUncertainty = false

    init(id: UInt64) { self.id = id }

    var hasUncertainReply: Bool { basal == .uncertainDelivery || bolus == .uncertainDelivery }
    // On a malformed stream retain only the presence of the token, never its attribution.
    var hasUnverifiedSignal: Bool { outcome == .incomplete && receivedUncertainty }
    var hasLinkProblem: Bool { saveFailed || link == .different || link == .missing }
    var hasReportProblem: Bool {
        switch mark {
        case .pending, .notObserved, .unchanged: return false
        case .same: return readToWrite == .different || readToWrite == .missing
        case .different, .missingID, .noCreation, .failed, .noRow: return true
        }
    }

    func reply(to command: HorizonCommand) -> HorizonReply {
        command == .basal ? basal : bolus
    }

    /// Exact repeats are harmless. Never "repair" missing evidence with a later callback.
    mutating func receive(_ frame: HorizonFrame) {
        guard frame.run == id else { return }
        if case .failed(uncertain: true) = frame.event { receivedUncertainty = true }
        if case let .unconfirmedCalls(uncertain) = frame.event {
            if uncertain { receivedUncertainty = true }
            invalidate()
            return
        }
        // A disagreement (including a missing exit) can only preserve a mention.
        // The second copy comes from the same observation and cannot establish a call.
        if case let .reported(_, _, repeated) = frame.event, receivedUncertainty != repeated {
            receivedUncertainty = true
            invalidate()
            return
        }
        guard outcome != .incomplete else { return }
        if events.indices.contains(frame.index), events[frame.index] == frame.event { return }
        guard frame.index == events.count else {
            invalidate()
            return
        }
        let event = frame.event
        events.append(event)
        switch (phase, event) {
        case let (.initial, .began(date)) where date.timeIntervalSinceReferenceDate.isFinite:
            startedAt = date
            phase = .calculating
        case (.calculating, .created):
            phase = .created
        case (.created, .saveFailed) where !saveFailed:
            saveFailed = true
        case (.created, .calculationReady):
            phase = .ready
        case (.ready, .automatic):
            phase = .automatic
        case (.automatic, .suspended):
            phase = .paused
        case (.automatic, .manual):
            phase = .manual
        case let (.automatic, .selected(relation)) where relation != .notRead:
            link = relation
            phase = .selected
        case (.selected, .calling(.basal)):
            basal = .pending
            phase = .waiting(.basal)
        case (.selected, .calling(.bolus)), (.basalReturned, .calling(.bolus)):
            bolus = .pending
            phase = .waiting(.bolus)
        case (.waiting(.basal), .returned(.basal)):
            basal = .returned
            phase = .basalReturned
        case (.waiting(.bolus), .returned(.bolus)):
            bolus = .returned
            phase = .bolusReturned
        case (.ready, .finished(false)):
            seal(.calculationOnly)
        case (.paused, .finished(false)):
            seal(.suspended)
        case (.selected, .finished(true)):
            seal(.noCommand)
        case (.basalReturned, .finished(true)), (.bolusReturned, .finished(true)):
            seal(.returned)
        case let (.waiting(command), .failed(uncertain)):
            let reply: HorizonReply = uncertain ? .uncertainDelivery : .error
            if command == .basal { basal = reply } else { bolus = reply }
            seal(.driverFailed)
        case (.calculating, .failed(false)), (.created, .failed(false)):
            seal(.calculationFailed)
        case (.automatic, .failed(false)):
            seal(.preparationFailed)
        case (.manual, .failed(false)):
            seal(.manual)
        case let (.ended, .reported(result, relation, _)) where mark == .pending:
            // A successful save has a second row to compare iff a first lookup was observed.
            let saved = [.same, .different, .missingID, .noCreation].contains(result)
            let comparable = saved && link != .notRead
            guard result != .pending, comparable == (relation != .notRead),
                  !saved || (result == .noCreation) == !events.contains(.created)
            else {
                invalidate()
                return
            }
            mark = result
            readToWrite = relation
        default:
            invalidate()
        }
    }

    private mutating func seal(_ result: Outcome) {
        phase = .ended
        outcome = result
        // Absence is evidence only once the full attempt has ended in a valid state.
        if basal == .unknown { basal = .notCalled }
        if bolus == .unknown { bolus = .notCalled }
    }

    mutating func invalidate() {
        phase = .ended
        outcome = .incomplete
        basal = .unknown
        bolus = .unknown
        link = .notRead
        mark = .pending
        readToWrite = .notRead
        saveFailed = false
        events.removeAll()
    }
}
#endif
