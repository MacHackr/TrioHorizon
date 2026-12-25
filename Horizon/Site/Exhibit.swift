import Foundation

// Synthetic teaching sequences. No application history, stored inputs or hardware.
private struct Snapshot: Encodable {
    let step: String
    let headline: String
    let replies: [String]
    let states: [String]
    let caveat: String?
    let details: [String]
    let outcome: String
    let mark: String
    let readToWrite: String
    let separate: String?
}

// Names correspond to the messages omitted before numbering in H16.
private enum Loss: String, CaseIterable {
    case intact, exit, report, both
}

private enum Example: String, CaseIterable {
    case basal, bolus, regular, idle, paused, error, pending, gap, changed, separate

    func snapshots(removing loss: Loss = .intact) -> [Snapshot] {
        precondition(loss == .intact || self == .bolus)
        let copy = HorizonText.german
        let date = Date(timeIntervalSince1970: 1_800_000_000)
        var record = HorizonRecord(id: 1)
        var sequence = 0
        var snapshots: [Snapshot] = []

        func advance(_ label: String, _ events: [HorizonEvent], separate: HorizonSignal.Source? = nil) {
            for event in events {
                record.receive(.init(run: 1, index: sequence, event: event))
                sequence += 1
            }
            let summary = copy.summary(record)
            snapshots.append(Snapshot(
                step: label, headline: summary.headline,
                replies: [summary.basal, summary.bolus], states: [record.basal.rawValue, record.bolus.rawValue],
                caveat: summary.caveat, details: summary.details, outcome: record.outcome.rawValue,
                mark: record.mark.rawValue, readToWrite: record.readToWrite.rawValue,
                separate: separate.map(copy.source)
            ))
        }

        advance("Loop gestartet", [.began(date)])
        advance("Berechnung abgeschlossen", [.created, .calculationReady, .automatic])
        if self == .paused {
            advance("Pause gemeldet", [.suspended, .finished(enacted: false), .reported(.same, readToWrite: .notRead, uncertain: false)])
            return snapshots
        }
        let marked = HorizonEvent.reported(.same, readToWrite: .same, uncertain: self == .basal || self == .bolus || self == .gap)
        if self == .idle {
            advance("Ohne Auftrag beendet", [.selected(.same), .finished(enacted: true), marked])
            return snapshots
        }
        advance("Basalaufruf begonnen", [.selected(.same), .calling(.basal)])
        if self == .basal {
            advance("Abbruch beim Basalaufruf", [.failed(uncertain: true), marked])
            return snapshots
        }
        if self == .gap {
            sequence += 1 // The observed basal reply is lost on the way to the journal.
            advance("Lücke im Protokoll", [.calling(.bolus)])
            advance("Unbestätigter Hinweis", [.failed(uncertain: true), marked])
            return snapshots
        }
        advance("Basalrückmeldung eingetroffen", [.returned(.basal)])
        advance("Bolusaufruf begonnen", [.calling(.bolus)])
        switch self {
        case .bolus, .error:
            var events: [HorizonEvent] = []
            if loss != .exit && loss != .both { events.append(.failed(uncertain: self == .bolus)) }
            if loss != .report && loss != .both { events.append(marked) }
            advance("Abbruch beim Bolusaufruf", events)
        case .pending:
            break
        case .changed:
            advance("Beide Antworten eingetroffen", [.returned(.bolus), .finished(enacted: true)])
            advance("Andere Zeile markiert", [.reported(.different, readToWrite: .different, uncertain: false)])
        case .separate, .regular:
            advance("Beide Antworten eingetroffen", [.returned(.bolus), .finished(enacted: true), marked])
            if self == .separate { advance("Spätere Treibermeldung", [], separate: .driverError) }
        case .basal, .paused, .idle, .gap: preconditionFailure("already handled")
        }
        return snapshots
    }
}

@main
struct Exhibit {
    private struct Output: Encodable {
        let samples: [String: [Snapshot]]
        let endings: [String: Snapshot]
        let boundary: String
        let signalHeading: String
        let signalScope: String
        let phrases: [String: String]
    }

    static func main() throws {
        let copy = HorizonText.german
        let entries = Dictionary(uniqueKeysWithValues: Example.allCases.map { ($0.rawValue, $0.snapshots()) })
        let endings = Dictionary(uniqueKeysWithValues: Loss.allCases.map { loss in
            (loss.rawValue, Example.bolus.snapshots(removing: loss).last!)
        })
        let replies: [HorizonReply] = [.unknown, .pending, .returned, .error, .notCalled, .uncertainDelivery]
        let phrases = Dictionary(uniqueKeysWithValues: replies.map { ($0.rawValue, copy.reply($0)) })
        let value = Output(samples: entries, endings: endings, boundary: copy.boundary, signalHeading: copy.signalHeading,
                           signalScope: copy.signalScope, phrases: phrases)
        FileHandle.standardOutput.write(try JSONEncoder().encode(value))
    }
}
