#if TRIO_HORIZON
import Foundation

/// A separate channel for explicit uncertainty outside a command's own completion.
/// These observations have no run identifier and cannot update a HorizonRecord.
struct HorizonSignal: Identifiable, Equatable, Sendable {
    enum Source: String, Sendable {
        case driverError, deviceStatus
    }

    var id: Source { source }
    let source: Source
    let received: Date?

    init(_ source: Source, at date: Date) {
        self.source = source
        received = date.timeIntervalSinceReferenceDate.isFinite ? date : nil
    }
}

struct HorizonSignals: Equatable, Sendable {
    private(set) var recent: [HorizonSignal] = []
    private(set) var clockMovedBackwards = false

    mutating func receive(_ signal: HorizonSignal) {
        if let latest = recent.first?.received, let incoming = signal.received, incoming < latest {
            clockMovedBackwards = true
        }
        // Keep only the last positive observation from each source, in arrival order.
        recent.removeAll { $0.source == signal.source }
        recent.insert(signal, at: 0)
    }
}
#endif
