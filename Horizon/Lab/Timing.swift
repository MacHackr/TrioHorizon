// Time the producer and a complete serial handover separately. No app, UI work or real queue.
import Foundation

@MainActor
func measureBatches(loops: Int, batch: Int) -> [Int] {
    precondition(loops >= batch && batch > 0 && loops.isMultiple(of: batch))
    let events: [HorizonEvent] = [
        .created, .calculationReady, .automatic, .selected(.same), .calling(.basal), .returned(.basal),
        .calling(.bolus), .returned(.bolus), .finished(enacted: true), .reported(.same, readToWrite: .same, uncertain: false)
    ]
    var number = 0
    var submitting: UInt64 = 0
    var complete: UInt64 = 0
    var count = 0

    // One equal-length warm-up phase in each new process. No process startup or file I/O timed.
    for phase in 0 ..< 2 {
        for _ in 0 ..< (loops / batch) {
            let start = DispatchTime.now().uptimeNanoseconds
            for _ in 0 ..< batch {
                number += 1
                let run = HorizonMonitor.recorder.begin(at: Date(timeIntervalSince1970: Double(number)))
                for event in events { run.note(event) }
            }
            let submitted = DispatchTime.now().uptimeNanoseconds
            let jobs = HeldQueue.main.take()
            for work in jobs { work() }
            let end = DispatchTime.now().uptimeNanoseconds
            if phase == 1 {
                submitting += submitted - start
                complete += end - start
                count += jobs.count
            }
            let latest = HorizonHistory.session.journal.records.first
            precondition(latest?.id == UInt64(number) && latest?.outcome == .returned && latest?.mark == .same)
        }
    }
    return [Int(submitting), Int(complete), count]
}
