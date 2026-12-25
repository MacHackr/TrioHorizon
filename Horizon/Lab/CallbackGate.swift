// Delayed-reply experiment. Only this test double owns the continuation at a stop.
// The fixture cannot advance until the observation has been captured and released.
import Foundation

final class CallbackGate {
    struct Stop {
        let phase: String
        let release: () -> Void
    }

    private let channel = AsyncStream<Stop>.makeStream(bufferingPolicy: .bufferingOldest(1))
    var stops: AsyncStream<Stop> { channel.stream }

    func wait(at phase: String, release: @escaping () -> Void) {
        guard case .enqueued = channel.continuation.yield(Stop(phase: phase, release: release)) else {
            preconditionFailure("An earlier stop was not released")
        }
    }

    func afterRead() async {
        await withCheckedContinuation { continuation in
            wait(at: "read") { continuation.resume() }
        }
    }

    func finish() { channel.continuation.finish() }
}

struct StopSnapshot: Encodable {
    let phase: String
    let cancelled: Bool
    // The test driver's own record. No future response is leaked to the observation.
    let entered: [String]
    let mode: DosingMode
    let suspended: Bool
    let manual: Bool
    let loopRunning: Bool
    let lastLoop: Date?
    let error: String?
    let selected: String?
    let rows: [Row]
    let effects: [String]
    let basalLog: Bool
    var observation: [String: String] = [:]
}

extension Fixture {
    func runWithStops() async -> LabResult {
        let store = determinationStorage
        let task = Task {
            let result = await run()
            store.gate.finish()
            return result
        }
        var snapshots: [StopSnapshot] = []
        for await stop in store.gate.stops {
            if input.cancelAt == stop.phase { task.cancel() }
            var item = StopSnapshot(
                phase: stop.phase, cancelled: task.isCancelled, entered: pump.calls.map(\.kind),
                mode: dosingMode, suspended: pump.suspended, manual: isManualTempBasal,
                loopRunning: !effects.contains("released"), lastLoop: lastLoopDate, error: lastErrorText,
                selected: store.selected, rows: store.rows.map(Row.init), effects: effects, basalLog: store.basalLog
            )
            #if TRIO_HORIZON
            item.observation = await withCheckedContinuation { continuation in
                DispatchQueue.main.async {
                    let record = HorizonHistory.session.journal.records[0]
                    continuation.resume(returning: [
                        "run": String(record.id), "outcome": record.outcome.rawValue,
                        "basal": record.basal.rawValue, "bolus": record.bolus.rawValue,
                        "link": record.link.rawValue, "mark": record.mark.rawValue
                    ])
                }
            }
            #endif
            snapshots.append(item)
            stop.release()
        }
        var result = await task.value
        result.stops = snapshots
        result.cancelledAtExit = task.isCancelled
        return result
    }
}
