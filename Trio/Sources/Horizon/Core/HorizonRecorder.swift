#if TRIO_HORIZON
import Foundation

/// Serial numbers, not timestamps, bind observations to a loop. The sink must only enqueue frames.
/// Locks protect the small counters and temporary ID. No callback or await under either lock.
final class HorizonRecorder: @unchecked Sendable {
    typealias Sink = @Sendable (HorizonFrame) -> Void
    private let lock = NSLock()
    private var sequence: UInt64 = 0
    private let enqueue: Sink

    init(enqueue: @escaping Sink) { self.enqueue = enqueue }

    func observe(
        at start: Date,
        uncertain: (Error) -> Bool,
        operation: () async throws -> Bool
    ) async rethrows -> Bool {
        let run = lock.withLock {
            sequence += 1
            return HorizonRun(number: sequence, enqueue: enqueue)
        }
        run.note(.began(start))
        do {
            let enacted = try await HorizonRun.$current.withValue(run, operation: operation)
            run.note(.finished(enacted: enacted))
            return enacted
        } catch {
            run.note(.failed(uncertain: uncertain(error)))
            throw error
        }
    }
}

final class HorizonRun: @unchecked Sendable {
    @TaskLocal static var current: HorizonRun?

    private let number: UInt64
    private let enqueue: HorizonRecorder.Sink
    private let lock = NSLock()
    private var next = 0
    private var createdID: UUID?

    fileprivate init(number: UInt64, enqueue: @escaping HorizonRecorder.Sink) {
        self.number = number
        self.enqueue = enqueue
    }

    /// The object's UUID never enters a frame or the user-facing history.
    func created(_ id: UUID?) {
        lock.withLock { createdID = id }
        note(.created)
    }

    func selected(_ id: UUID?) {
        let link: HorizonLink = lock.withLock {
            defer { createdID = nil }
            guard let createdID, let id else { return .missing }
            return createdID == id ? .same : .different
        }
        note(.selected(link))
    }

    func note(_ event: HorizonEvent) {
        let frame = lock.withLock {
            defer { next += 1 }
            return HorizonFrame(run: number, index: next, event: event)
        }
        enqueue(frame)
    }
}
#endif
