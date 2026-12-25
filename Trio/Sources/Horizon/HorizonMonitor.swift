#if TRIO_HORIZON
#if os(iOS) && !targetEnvironment(simulator)
#error("Trio Horizon is a simulation-only research feature. Use an iOS simulator.")
#endif
import Foundation
import Observation
#if canImport(LoopKit)
import LoopKit
#endif

/// Delivery to the view is asynchronous and one-way. No access to APSManager, devices or storage.
@MainActor @Observable final class HorizonHistory {
    static let session = HorizonHistory()
    private var snapshot = HorizonSnapshot()
    var journal: HorizonJournal { snapshot.journal }
    var signals: HorizonSignals { snapshot.signals }

    fileprivate func publish(_ value: HorizonSnapshot) {
        snapshot = value
    }
}

enum HorizonMonitor {
    private static let mailbox = HorizonMailbox()

    static let recorder = HorizonRecorder { frame in
        if mailbox.offer(frame) { scheduleUpdate() }
    }

    static func observe(_ source: HorizonSignal.Source, at date: Date) {
        let signal = HorizonSignal(source, at: date)
        if mailbox.offer(signal) { scheduleUpdate() }
    }

    private static func scheduleUpdate() {
        // Never capture an event or a stale snapshot in an outstanding main-queue operation.
        DispatchQueue.main.async { HorizonHistory.session.publish(mailbox.take()) }
    }

    static func classify(_ error: Error) -> HorizonFailure {
        if case PumpManagerError.uncertainDelivery = error { return .uncertainDelivery }
        if case let APSError.pumpError(inner) = error {
            if case PumpManagerError.uncertainDelivery = inner { return .uncertainDelivery }
            return .pump
        }
        return error is PumpManagerError ? .pump : .other
    }
}
#endif
