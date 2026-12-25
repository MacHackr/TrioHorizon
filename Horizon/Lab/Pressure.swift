// H7. Hold the scheduling boundary, leaving both monitor implementations intact otherwise.
import Foundation

enum PumpManagerError: Error { case uncertainDelivery }
enum APSError: Error { case pumpError(Error) }

final class HeldQueue: @unchecked Sendable {
    static let main = HeldQueue()
    typealias Job = @MainActor @Sendable () -> Void
    private let lock = NSLock()
    private var jobs: [Job] = []

    func async(_ job: @escaping Job) {
        lock.withLock { jobs.append(job) }
    }

    func take() -> [Job] {
        lock.withLock {
            let ready = jobs
            jobs = []
            return ready
        }
    }
}

@MainActor
private struct Trial {
    let batch: Int
    var journal = HorizonJournal()
    var signals = HorizonSignals()
    var inputs = 0
    var turns = 0
    var jobs = 0
    var maximum = 0
    var pending = 0
    var previous: (HorizonRun, UInt64, Int)?

    mutating func flush() {
        let buffer = HeldQueue.main.take()
        guard !buffer.isEmpty else { return }
        turns += 1
        jobs += buffer.count
        maximum = max(maximum, buffer.count)
        let view = HorizonHistory.session
        for work in buffer {
            work()
            if let newest = view.journal.records.first, newest.basal == .pending || newest.bolus == .pending {
                pending += 1
            }
        }
        // Every *delivered batch* must match the continuously reduced reference in full.
        precondition(view.journal == journal && view.signals == signals)
        precondition(HeldQueue.main.take().isEmpty)
    }

    mutating func tick() {
        inputs += 1
        if batch > 0 && inputs.isMultiple(of: batch) { flush() }
    }

    mutating func frame(_ run: UInt64, _ index: Int, _ event: HorizonEvent) {
        journal.receive(HorizonFrame(run: run, index: index, event: event))
        tick()
    }

    mutating func report() {
        if let (observer, run, index) = previous {
            let link: HorizonLink = run.isMultiple(of: 3) ? .different : .same
            let event: HorizonEvent = .reported(.same, readToWrite: link, uncertain: run.isMultiple(of: 8))
            observer.note(event)
            frame(run, index, event)
            previous = nil
        }
    }

    mutating func loop(_ run: UInt64) {
        let clock = Date(timeIntervalSince1970: Double(run) * 300 - (run == 3 ? 3600 : 0))
        let observer = HorizonMonitor.recorder.begin(at: clock)
        frame(run, 0, .began(clock))
        report() // The previous run may be marked only after the next one's start.
        var events: [HorizonEvent] = [
            .created, .calculationReady, .automatic, .selected(.same),
            .calling(.basal), .returned(.basal), .calling(.bolus)
        ]
        if run.isMultiple(of: 4) {
            events += [.failed(uncertain: run.isMultiple(of: 8))]
        } else {
            events += [.returned(.bolus), .finished(enacted: true)]
        }
        for (index, event) in events.enumerated() {
            observer.note(event)
            frame(run, index + 1, event)
        }
        previous = (observer, run, events.count + 1)
    }

    mutating func signal(_ index: Int) {
        let source: HorizonSignal.Source = index.isMultiple(of: 2) ? .driverError : .deviceStatus
        let date = Date(timeIntervalSince1970: Double(index == 3 ? 0 : index))
        HorizonMonitor.observe(source, at: date)
        signals.receive(HorizonSignal(source, at: date))
        tick()
    }

    mutating func execute(loops: Int, messages: Int) -> [String: Int] {
        for i in 0 ..< max(loops, messages) {
            if i < loops { loop(UInt64(i + 1)) }
            if i < messages { signal(i + 1) }
        }
        report()
        flush()
        precondition(journal.records.count == min(loops, HorizonJournal.capacity))
        precondition(journal.hasOmissions == (loops > HorizonJournal.capacity))
        precondition(journal.clockMovedBackwards == (loops >= 3))
        precondition(signals.recent.count == min(messages, 2))
        precondition(signals.clockMovedBackwards == (messages >= 3))
        return ["inputs": inputs, "turns": turns, "jobs": jobs, "peakQueued": maximum,
                "pendingSnapshots": pending, "runsRetained": journal.records.count,
                "signalsRetained": signals.recent.count]
    }
}

@main
struct Pressure {
    @MainActor static func main() throws {
        let args = CommandLine.arguments.dropFirst().compactMap { Int($0) }
        #if HORIZON_TIMING
        let report = measureBatches(loops: args[0], batch: args[1])
        #else
        precondition(args.count == 3)
        var trial = Trial(batch: args[0])
        let report = trial.execute(loops: args[1], messages: args[2])
        #endif
        FileHandle.standardOutput.write(try JSONEncoder().encode(report))
    }
}
