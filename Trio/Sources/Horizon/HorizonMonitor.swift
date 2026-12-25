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
    private(set) var journal = HorizonJournal()
    private(set) var signals = HorizonSignals()

    fileprivate func receive(_ frame: HorizonFrame) {
        journal.receive(frame)
    }

    fileprivate func receive(_ signal: HorizonSignal) {
        signals.receive(signal)
    }
}

enum HorizonMonitor {
    static let recorder = HorizonRecorder { frame in
        DispatchQueue.main.async { HorizonHistory.session.receive(frame) }
    }

    static func observe(_ source: HorizonSignal.Source, at date: Date) {
        let signal = HorizonSignal(source, at: date)
        DispatchQueue.main.async { HorizonHistory.session.receive(signal) }
    }

    static func uncertain(_ error: Error) -> Bool {
        if case PumpManagerError.uncertainDelivery = error { return true }
        if case let APSError.pumpError(inner) = error, case PumpManagerError.uncertainDelivery = inner { return true }
        return false
    }
}
#endif
