#if TRIO_HORIZON
import Foundation

/// Serial numbers, not timestamps, bind observations to a loop. The sink must not wait for the UI.
/// Locks protect the small counters and temporary IDs. No callback or await under either lock.
final class HorizonRecorder: @unchecked Sendable {
    typealias Sink = @Sendable (HorizonFrame) -> Void
    private let lock = NSLock()
    private var sequence: UInt64 = 0
    private let enqueue: Sink

    init(enqueue: @escaping Sink) { self.enqueue = enqueue }

    func begin(at start: Date) -> HorizonRun {
        let run = lock.withLock {
            sequence += 1
            return HorizonRun(number: sequence, enqueue: enqueue)
        }
        run.note(.began(start))
        return run
    }
}

/// Two facts, retained only until the run ends. Never infer a dose or a result from them.
struct HorizonInvocations: Equatable, Sendable {
    var basal = false
    var bolus = false
}

/// A negative decision needs an explicit observation in the other arm.
/// nil means no observation, including the unreachable step after a basal error.
struct HorizonBranches: Equatable, Sendable {
    var basal: Bool?
    var bolus: Bool?
}

/// A pump error rules out treating a missing observation as proof of a pre-call failure.
/// The type alone cannot identify a call.
enum HorizonFailure: Sendable { case other, pump, uncertainDelivery }

final class HorizonRun: @unchecked Sendable {
    @TaskLocal static var current: HorizonRun?
    @TaskLocal static var reporting: HorizonRun?

    private let number: UInt64
    private let enqueue: HorizonRecorder.Sink
    private let lock = NSLock()
    private var next = 0
    private var observed = HorizonInvocations()
    private var branches: HorizonBranches?
    private var repeatedBranches = false
    private var failureSite: HorizonCommand?
    private var repeatedFailure = false
    private var createdID: UUID?
    private var sawCreation = false
    // App callers pass immutable NSManagedObjectID values, never managed objects or contexts.
    private var readID: AnyHashable?
    private var sawSelection = false
    private var reportMark: HorizonMark = .notObserved
    private var reportLink: HorizonLink = .notRead
    private var explicitUncertainty = false

    fileprivate init(number: UInt64, enqueue: @escaping HorizonRecorder.Sink) {
        self.number = number
        self.enqueue = enqueue
    }

    func observe(
        classify: (Error) -> HorizonFailure,
        operation: () async throws -> Bool
    ) async rethrows -> Bool {
        do {
            let enacted = try await Self.$current.withValue(self, operation: operation)
            finish(.finished(enacted: enacted))
            return enacted
        } catch {
            let failure = classify(error)
            finish(.failed(uncertain: failure == .uncertainDelivery), failure: failure)
            throw error
        }
    }

    /// Captured by the caller's defer on both normal and throwing exits.
    func recordBranches(_ value: HorizonBranches) {
        lock.withLock {
            if branches != nil { repeatedBranches = true }
            branches = value
        }
    }

    /// Only the direct failing completion can supply this fact. Never infer it from
    /// whichever call is still open, or retain the driver error in the observer.
    func recordFailure(_ site: HorizonCommand) {
        lock.withLock {
            if failureSite != nil { repeatedFailure = true }
            failureSite = site
        }
    }

    private func finish(_ terminal: HorizonEvent, failure: HorizonFailure? = nil) {
        let agrees = lock.withLock {
            // Repeat this bit in the existing report, even when the ordinary exit is invalid.
            explicitUncertainty = failure == .uncertainDelivery
            if let failure, failure != .other, !sawSelection { return false }
            if case .failed = terminal, sawSelection {
                let last: HorizonCommand? = observed.bolus ? .bolus : (observed.basal ? .basal : nil)
                guard let last, failureSite == last, !repeatedFailure else { return false }
            } else if failureSite != nil {
                return false
            }
            // A skipped or failed preparation may never reach the two branches. A
            // successful enactment must positively account for even an empty path.
            guard let branches else {
                return terminal != .finished(enacted: true) && observed == HorizonInvocations()
            }
            guard !repeatedBranches, branches.basal == observed.basal else { return false }
            if failureSite == .basal {
                // A throwing first call exits before the second decision.
                return branches.bolus == nil && !observed.bolus
            }
            return branches.bolus == observed.bolus
        }
        // Never send an ordinary result after a separate invalidation that could go missing.
        let outcome = agrees ? terminal : .unconfirmedCalls(uncertain: failure == .uncertainDelivery)
        note(outcome)
    }

    /// Finalization can overlap a newer loop. Do not recover this scope by asking for the latest run.
    func observeReport(_ operation: () async -> Void) async {
        await Self.$reporting.withValue(self, operation: operation)
        let event = lock.withLock {
            createdID = nil
            readID = nil
            return HorizonEvent.reported(reportMark, readToWrite: reportLink, uncertain: explicitUncertainty)
        }
        note(event)
    }

    /// No identifier enters a frame or the user-facing history.
    func created(_ id: UUID?) {
        lock.withLock {
            sawCreation = true
            createdID = id
        }
        note(.created)
    }

    func selected(_ id: UUID?, objectID: AnyHashable? = nil) {
        let link: HorizonLink = lock.withLock {
            sawSelection = true
            readID = objectID
            guard let createdID, let id else { return .missing }
            return createdID == id ? .same : .different
        }
        note(.selected(link))
    }

    func saved(_ id: UUID?, objectID: AnyHashable) {
        let (created, selected, newID, previousID) = lock.withLock { (sawCreation, sawSelection, createdID, readID) }
        let mark: HorizonMark
        if !created { mark = .noCreation }
        else if let newID, let id { mark = newID == id ? .same : .different }
        else { mark = .missingID }
        let relation: HorizonLink
        if !selected { relation = .notRead }
        else if let previousID { relation = previousID == objectID ? .same : .different }
        else { relation = .missing }
        report(mark, readToWrite: relation)
    }

    func report(_ mark: HorizonMark, readToWrite: HorizonLink = .notRead) {
        lock.withLock {
            reportMark = mark
            reportLink = readToWrite
        }
    }

    func note(_ event: HorizonEvent) {
        let frame = lock.withLock {
            if case let .calling(command) = event {
                switch command {
                case .basal: observed.basal = true
                case .bolus: observed.bolus = true
                }
            }
            defer { next += 1 }
            return HorizonFrame(run: number, index: next, event: event)
        }
        enqueue(frame)
    }
}
#endif
