import Foundation

/// A fixed catalogue for inspecting the presentation in isolation. No clock, driver, manager or storage.
struct ViewerSample: Sendable, Identifiable {
    enum ID: Hashable, Sendable {
        case task(Int)
        case empty, waiting, gap, changed, separate, earlier, evicted, repeatedTime

        func title(_ copy: HorizonText) -> String {
            switch self {
            case let .task(number):
                let first = (number - 1) % 24 + 1
                return "H1 · " + copy.text("Fälle", "Cases") + " \(first) / \(first + 24)"
            case .empty: return copy.text("Neue Sitzung", "New session")
            case .waiting: return copy.text("Ausstehende Antwort", "Pending reply")
            case .gap: return copy.text("Lücke im Verlauf", "Gap in record")
            case .changed: return copy.text("Andere Zeile markiert", "Different record marked")
            case .separate: return copy.text("Separate Meldung", "Separate report")
            case .earlier: return copy.text("Nach elf weiteren Läufen", "Eleven runs later")
            case .evicted: return copy.text("Nach zwölf weiteren Läufen", "Twelve runs later")
            case .repeatedTime: return copy.text("Zeitumstellung in Berlin", "Clock change in Berlin")
            }
        }
    }

    let id: ID
    let journal: HorizonJournal
    let signals: HorizonSignals

    /// A compact view is only defined for the twelve completed single-run tasks.
    /// Do not silently hide historical uncertainty or separate reports in other examples.
    var compactRecord: HorizonRecord? {
        guard case .task = id, journal.records.count == 1, let record = journal.records.first,
              !journal.clockMovedBackwards, !journal.hasOmissions, signals.recent.isEmpty,
              record.outcome != .inProgress, record.outcome != .incomplete,
              !record.hasLinkProblem, !record.hasReportProblem, record.mark != .pending
        else { return nil }
        return record
    }

    private init(
        _ id: ID, _ paths: [[HorizonEvent]], step: TimeInterval = 300,
        skipFirstReturn: Bool = false, report: HorizonSignal.Source? = nil
    ) {
        self.id = id
        var journal = HorizonJournal()
        var signals = HorizonSignals()
        // 00:30 UTC on 25 Oct 2026 for the two identical clock readings, otherwise a fixed summer day.
        let base = Date(timeIntervalSince1970: id == .repeatedTime ? 1_792_888_200 : 1_781_524_800)
        for (number, path) in paths.enumerated() {
            let time = base.addingTimeInterval(step * Double(number))
            let events = [HorizonEvent.began(time)] + path
            for (index, event) in events.enumerated() {
                if skipFirstReturn, event == .returned(.basal) { continue }
                journal.receive(.init(run: UInt64(number + 1), index: index, event: event))
            }
        }
        if let report { signals.receive(.init(report, at: base.addingTimeInterval(90))) }
        self.journal = journal
        self.signals = signals
    }

    static let all: [ViewerSample] = {
        let ready: [HorizonEvent] = [.created, .calculationReady]
        let plan = ready + [.automatic, .selected(.same)]
        let basal: [HorizonEvent] = [.calling(.basal), .returned(.basal)]
        let bolus: [HorizonEvent] = [.calling(.bolus), .returned(.bolus)]
        let matched: HorizonEvent = .reported(.same, readToWrite: .same, uncertain: false)
        let flagged: HorizonEvent = .reported(.same, readToWrite: .same, uncertain: true)
        let done: [HorizonEvent] = [.finished(enacted: true), matched]
        let first = plan + basal
        let both = first + bolus
        let idle = plan + done
        let uncertain = first + [.calling(.bolus), .failed(uncertain: true), flagged]
        let paused = ready + [.automatic, .suspended, .finished(enacted: false), .reported(.same, readToWrite: .notRead, uncertain: false)]
        let open = ready + [.finished(enacted: false), .reported(.notObserved, readToWrite: .notRead, uncertain: false)]
        // A task covers both H1 prehistories. A prior database row in H1 is not an
        // observation from the current viewer session. check.py verifies both cases.
        return [
            ViewerSample(.task(46), [plan + [.calling(.basal), .failed(uncertain: true), flagged]]),
            ViewerSample(.task(15), [plan + [.calling(.bolus), .failed(uncertain: false), matched]]),
            ViewerSample(.task(42), [paused]),
            ViewerSample(.task(17), [both + done]),
            ViewerSample(.task(48), [uncertain]),
            ViewerSample(.task(9), [plan + [.calling(.basal), .failed(uncertain: false), matched]]),
            ViewerSample(.task(25), [idle]),
            ViewerSample(.task(11), [plan + bolus + done]),
            ViewerSample(.task(40), [plan + [.calling(.bolus), .failed(uncertain: true), flagged]]),
            ViewerSample(.task(21), [plan + [.calling(.basal), .failed(uncertain: false), matched]]),
            ViewerSample(.task(44), [open]),
            ViewerSample(.task(5), [first + done]),
            ViewerSample(.empty, []),
            ViewerSample(.waiting, [first + [.calling(.bolus)]]),
            ViewerSample(.gap, [uncertain], skipFirstReturn: true),
            ViewerSample(.changed, [both + [.finished(enacted: true), .reported(.different, readToWrite: .different, uncertain: false)]]),
            ViewerSample(.separate, [both + done], report: .driverError),
            ViewerSample(.earlier, [uncertain] + Array(repeating: idle, count: 11)),
            ViewerSample(.evicted, [uncertain] + Array(repeating: idle, count: 12)),
            ViewerSample(.repeatedTime, [idle, idle], step: 3600)
        ]
    }()
}
