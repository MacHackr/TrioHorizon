#if TRIO_HORIZON
import Foundation

/// Text shared by the simulator and synthetic demonstration. No error messages or device IDs.
struct HorizonSummary: Equatable, Sendable {
    let headline: String
    let basal: String
    let bolus: String
    let caveat: String?
    let details: [String]
}

enum HorizonText: CaseIterable, Sendable {
    case german, english

    init(locale: Locale) {
        self = locale.language.languageCode?.identifier == "de" ? .german : .english
    }

    func text(_ de: String, _ en: String) -> String { self == .german ? de : en }

    var basalLabel: String { text("Temporäre Basalrate", "Temporary basal rate") }
    var bolusLabel: String { text("Automatischer Bolus", "Automatic bolus") }
    var boundary: String {
        text(
            "Die App beobachtet Aufrufe an den Pumpentreiber. Sie kann weder eine Insulinabgabe noch deren Ausbleiben belegen.",
            "The app observes calls to the pump driver. It cannot confirm or rule out insulin delivery."
        )
    }

    var earlierUncertainty: String {
        text(
            "In einem früheren Lauf meldete der Treiber eine ungewisse Abgabe. Spätere Läufe klären das nicht.",
            "The driver reported uncertain delivery in an earlier run. Later runs cannot resolve it."
        )
    }

    var session: String {
        text(
            "Bis zu 12 gestartete Loops seit dem Öffnen der App. Separate manuelle Aufrufe sind hier nicht erfasst.",
            "Up to 12 admitted loops since app launch. Separate manual commands are outside this record."
        )
    }

    var empty: String {
        text(
            "Für diese Sitzung ist noch kein Loop erfasst. Frühere Sitzungen sind hier nicht sichtbar.",
            "No loop recorded in this session yet. Earlier sessions are not available here."
        )
    }

    var signalHeading: String {
        text("Separat gemeldete Ungewissheit", "Uncertainty reported separately")
    }

    var signalScope: String {
        text(
            "Letzter Empfang je Quelle in dieser Sitzung. Keine Zuordnung zu einem bestimmten Aufruf. Die Meldungen können denselben Vorgang betreffen.",
            "Last received per source in this session. No link to a specific call. Reports may refer to the same event."
        )
    }

    func source(_ source: HorizonSignal.Source) -> String {
        switch source {
        case .driverError: return text("Fehlermeldung des Treibers", "Driver error report")
        case .deviceStatus: return text("Statusmeldung des Geräts", "Device status report")
        }
    }

    var omissions: String {
        text("Der Verlauf ist gekürzt oder hat Lücken.", "Some runs are missing or no longer shown.")
    }

    var clock: String {
        text(
            "Die Uhr ist zurückgesprungen. Die Reihenfolge folgt den Laufnummern.",
            "The clock moved backwards. Entries follow run numbers."
        )
    }

    func summary(_ item: HorizonRecord) -> HorizonSummary {
        let caveat: String?
        if item.link == .different || item.mark == .different || item.readToWrite == .different {
            caveat = text("Die Datensatzkennungen passen nicht zusammen.", "The record identifiers do not match.")
        } else if item.hasLinkProblem || item.hasReportProblem {
            caveat = text("Speicherung oder Zuordnung unklar.", "Storage or record matching is unclear.")
        } else {
            caveat = nil
        }
        return HorizonSummary(
            headline: headline(item), basal: reply(item.basal), bolus: reply(item.bolus),
            caveat: caveat, details: provenance(item)
        )
    }

    func reply(_ value: HorizonReply) -> String {
        switch value {
        case .unknown: return text("Unbekannt", "Unknown")
        case .pending: return text("Aufruf begonnen, Antwort offen", "Call started, no reply observed")
        case .notCalled: return text("Kein Aufruf", "No call")
        case .returned: return text("Rückkehr ohne Fehler", "Returned without error")
        case .error: return text("Aufruffehler, Abgabe offen", "Call error, delivery unknown")
        case .uncertainDelivery: return text("Abgabe laut Treiber ungewiss", "Driver reported uncertain delivery")
        }
    }

    private func headline(_ item: HorizonRecord) -> String {
        switch item.outcome {
        case .inProgress:
            return text("Der Abschluss ist noch offen", "End of run not yet observed")
        case .incomplete:
            return text("Lückenhafter oder widersprüchlicher Verlauf", "Incomplete or inconsistent record")
        case .calculationOnly:
            return text("Nur Berechnung", "Calculation only")
        case .suspended:
            return text("Die Pumpe war pausiert", "The pump was suspended")
        case .manual:
            return text("Eine manuelle temporäre Basalrate war aktiv", "A manual temporary basal rate was active")
        case .noCommand:
            return text("Kein automatischer Aufruf", "No automatic call")
        case .returned:
            return text("Rückmeldung ohne Fehler", "Driver returned without error")
        case .calculationFailed:
            return text("Abbruch bei der Berechnung oder Prüfung", "Stopped during calculation or validation")
        case .preparationFailed:
            return text("Abbruch vor dem ersten Aufruf", "Stopped before the first call")
        case .driverFailed:
            return item.hasUncertainReply
                ? text("Der Treiber meldete eine ungewisse Abgabe", "The driver reported uncertain delivery")
                : text("Ein Aufruf endete mit einem Fehler", "A call returned an error")
        }
    }

    private func provenance(_ item: HorizonRecord) -> [String] {
        if item.outcome == .incomplete {
            return [text("Keine verlässliche Zuordnung möglich.", "Cannot reliably match these observations.")]
        }
        var lines: [String] = []
        if item.saveFailed {
            lines.append(text("Fehler beim Speichern der Berechnung.", "Failed to save the calculation."))
        }
        switch item.link {
        case .notRead: break
        case .same:
            lines.append(text("Beim Lesen stimmte die Berechnungs-ID überein.", "The calculation ID matched at read time."))
        case .different:
            lines.append(text("Beim Lesen fand die App eine andere Berechnungs-ID.", "The app read a different calculation ID."))
        case .missing:
            lines.append(text("Beim Lesen fehlte eine Berechnungs-ID.", "A calculation ID was missing at read time."))
        }
        switch item.mark {
        case .pending:
            lines.append(text("Spätere Markierung noch offen.", "Later marking still pending."))
        case .notObserved:
            lines.append(text("Keine spätere Markierung beobachtet.", "No later marking observed."))
        case .noRow:
            lines.append(text("Kein Datensatz zum Markieren gefunden.", "No record found to mark."))
        case .failed:
            lines.append(text("Fehler beim späteren Abrufen oder Speichern.", "Later lookup or save failed."))
        case .unchanged:
            lines.append(text("Beim Markieren war keine Änderung zu speichern.", "No change to save at marking."))
        case .same:
            lines.append(text("Beim Markieren stimmte die Berechnungs-ID überein.", "The calculation ID matched at marking."))
        case .different:
            lines.append(text("Beim Markieren fand die App eine andere Berechnungs-ID.", "The marked calculation ID differed."))
        case .missingID:
            lines.append(text("Beim Markieren fehlte eine Berechnungs-ID.", "A calculation ID was missing at marking."))
        case .noCreation:
            lines.append(text("Eine Zeile wurde markiert, ohne dass eine neue Berechnung erfasst wurde.",
                              "A row was marked without an observed new calculation."))
        }
        switch item.readToWrite {
        case .notRead: break
        case .same:
            lines.append(text("Gelesen und markiert wurde dieselbe Zeile.", "The same row was read and marked."))
        case .different:
            lines.append(text("Gelesen und markiert wurden verschiedene Zeilen.", "Different rows were read and marked."))
        case .missing:
            lines.append(text("Die beiden Zeilen waren nicht vergleichbar.", "The two rows could not be compared."))
        }
        return lines
    }
}
#endif
