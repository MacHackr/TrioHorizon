import Foundation

@main
struct SampleProbe {
    struct Task: Encodable {
        let number: Int
        let replies: [String]
        let outcome: String
        let link: String
        let mark: String
        let readToWrite: String
        let compact: [String]
        let detail: [String]
    }

    static func main() throws {
        let samples = ViewerSample.all
        precondition(Set(samples.map(\.id)).count == samples.count)
        let zone = TimeZone(identifier: "Europe/Berlin")!
        let locale = Locale(identifier: "de_DE")
        let format = HorizonTimestamp(locale: locale, timeZone: zone)
        let copy = HorizonText(locale: locale)
        var tasks: [Task] = []
        for sample in samples {
            for language in HorizonText.allCases { precondition(!sample.id.title(language).isEmpty) }
            let view = HorizonOverview(sample.journal, groupRepeats: true)
            if let row = sample.compactRecord {
                guard case let .task(number) = sample.id else { preconditionFailure("unexpected compact view") }
                let first = (number - 1) % 24 + 1
                precondition(sample.id.title(.german) == "H1 · Fälle \(first) / \(first + 24)")
                precondition(sample.id.title(.english) == "H1 · Cases \(first) / \(first + 24)")
                precondition(row == view.latest && view.earlier.isEmpty)
                let summary = copy.summary(row)
                let content = [copy.boundary, format.label(row), copy.timeContext, copy.basalLabel + " · " + summary.basal,
                               copy.bolusLabel + " · " + summary.bolus] + [summary.caveat].compactMap { $0 }
                tasks.append(Task(number: number, replies: [row.basal.rawValue, row.bolus.rawValue],
                                  outcome: row.outcome.rawValue, link: row.link.rawValue, mark: row.mark.rawValue,
                                  readToWrite: row.readToWrite.rawValue, compact: content,
                                  detail: [summary.headline] + summary.details))
                continue
            }
            switch sample.id {
            case .task: preconditionFailure("completed task missing compact view")
            case .empty: precondition(view.latest == nil && sample.signals.recent.isEmpty)
            case .waiting: precondition(view.latest?.bolus == .pending && view.latest?.basal == .returned)
            case .gap:
                precondition(view.latest?.hasUnverifiedSignal == true && view.latest?.hasUncertainReply == false)
                precondition(view.latest?.basal == .unknown && view.latest?.bolus == .unknown)
            case .changed: precondition(view.latest?.readToWrite == .different && view.latest?.hasReportProblem == true)
            case .separate:
                precondition(sample.signals.recent.map(\.source) == [.driverError])
                precondition(view.latest?.outcome == .returned && view.latest?.hasUncertainReply == false)
            case .earlier:
                precondition(view.earlierNotice == .uncertainty && !view.hasOmissions)
                precondition(view.earlier.map { $0.records.count } == [10, 1])
            case .evicted:
                precondition(view.earlierNotice == nil && view.hasOmissions)
                precondition(view.earlier.map { $0.records.count } == [11])
            case .repeatedTime:
                let dates = sample.journal.records.compactMap(\.startedAt)
                precondition(dates.count == 2 && !view.clockMovedBackwards)
                precondition(format.date(dates[0]) != format.date(dates[1]))
                precondition(zone.secondsFromGMT(for: dates[0]) == 3600 && zone.secondsFromGMT(for: dates[1]) == 7200)
            }
        }
        precondition(samples.count == 20 && tasks.count == 12)
        print(String(decoding: try JSONEncoder().encode(tasks), as: UTF8.self))
    }
}
