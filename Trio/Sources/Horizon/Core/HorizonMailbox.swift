#if TRIO_HORIZON
import Foundation

/// One value for both observation channels. Each channel enforces its own retention limit.
struct HorizonSnapshot: Equatable, Sendable {
    fileprivate(set) var journal = HorizonJournal()
    fileprivate(set) var signals = HorizonSignals()
}

/// Reduce every input, coalesce only view updates. The single consumer must publish snapshots
/// serially. A producer that receives true must schedule one take, without capturing the input.
final class HorizonMailbox: @unchecked Sendable {
    private let lock = NSLock()
    private var state = HorizonSnapshot()
    private var awaitingTake = false

    func offer(_ frame: HorizonFrame) -> Bool {
        lock.withLock {
            state.journal.receive(frame)
            return requestUpdate()
        }
    }

    func offer(_ signal: HorizonSignal) -> Bool {
        lock.withLock {
            state.signals.receive(signal)
            return requestUpdate()
        }
    }

    func take() -> HorizonSnapshot {
        lock.withLock {
            // Another producer may schedule the next take before this value is displayed.
            awaitingTake = false
            return state
        }
    }

    // Only while holding the lock. No UI, external calls or asynchronous work in this section.
    private func requestUpdate() -> Bool {
        guard !awaitingTake else { return false }
        awaitingTake = true
        return true
    }
}
#endif
