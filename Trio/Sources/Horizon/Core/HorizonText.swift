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

/// Render starts and separately received signals in the viewer's time zone.
/// A local clock reading can occur twice when daylight saving time ends.
struct HorizonTimestamp: Sendable {
    let locale: Locale
    let timeZone: TimeZone

    func date(_ instant: Date) -> String {
        var format = Date.FormatStyle.dateTime.year().month(.abbreviated).day().hour().minute().second()
            .timeZone(.localizedGMT(.short)).locale(locale)
        format.timeZone = timeZone
        return instant.formatted(format)
    }

    func label(_ record: HorizonRecord) -> String {
        let copy = HorizonText(locale: locale)
        let label = copy.text("Lauf \(record.id)", "Run \(record.id)")
        guard let start = record.startedAt else { return label }
        return label + " · " + copy.text("Start ", "Started ") + date(start)
    }
}

enum HorizonText: CaseIterable, Sendable {
    case german, english

    init(locale: Locale) {
        self = locale.language.languageCode?.identifier == "de" ? .german : .english
    }

    func text(_ de: String, _ en: String) -> String { self == .german ? de : en }

    /// lastError includes sources outside the loop. Its UI timestamp is set on receipt.
    static func errorHeading(at time: String, locale: Locale) -> String? {
        switch locale.language.languageCode?.identifier {
        case "de": return "Fehler · im Status erfasst um \(time)"
        case "en": return "Error · added to status at \(time)"
        default: return nil
        }
    }

    /// Only the open-loop ring encodes this flag. Preserve unreviewed language versions.
    static func openLoopStatus(_ status: String, hasDeviceIssue: Bool, locale: Locale) -> String {
        guard hasDeviceIssue else { return status }
        switch locale.language.languageCode?.identifier {
        case "de": return status + ", Hinweis zu Pumpe oder Glukosedaten"
        case "en": return status + ", pump or glucose data notice"
        default: return status
        }
    }

    var basalLabel: String { text("Temporäre Basalrate", "Temporary basal rate") }
    var bolusLabel: String { text("Automatischer Bolus", "Automatic bolus") }
    var timeContext: String {
        text(
            "Ring und Statustitel können sich auf einen früheren Lauf beziehen.",
            "The ring and status title can refer to an earlier run."
        )
    }
    var boundary: String {
        text(
            "Die App beobachtet Aufrufe an den Pumpentreiber. Sie kann weder eine Insulinabgabe noch deren Ausbleiben belegen.",
            "The app observes calls to the pump driver. It cannot confirm or rule out insulin delivery."
        )
    }

    func earlier(_ notice: HorizonOverview.EarlierNotice) -> String {
        switch notice {
        case .uncertainty:
            return text(
                "In einem früheren Lauf meldete der Treiber eine ungewisse Abgabe. Spätere Läufe klären das nicht.",
                "The driver reported uncertain delivery in an earlier run. Later runs cannot resolve it."
            )
        case .unverifiedSignal:
            return text(
                "Im früheren Verlauf gibt es einen unbestätigten Hinweis auf ungewisse Abgabe. Die Zuordnung ist offen.",
                "An earlier, incomplete record mentions uncertain delivery. The report and its source are unverified."
            )
        case .callError:
            return text(
                "In einem früheren Lauf kam ein Aufruffehler zurück. Ob Insulin abgegeben wurde, bleibt offen.",
                "An earlier call returned an error. Whether insulin was delivered remains unknown."
            )
        case .incomplete:
            return text(
                "Ein früherer Lauf ist unvollständig erfasst. Seine Aufrufergebnisse sind unbekannt.",
                "An earlier run has an incomplete record. Its call results are unknown."
            )
        }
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
        let matching: String?
        if item.hasUnverifiedSignal {
            matching = text(
                "Unbestätigter Hinweis auf ungewisse Abgabe in der lückenhaften Spur. Keine sichere Zuordnung.",
                "Unverified mention of uncertain delivery in the incomplete record. No reliable attribution."
            )
        } else if item.link == .different || item.mark == .different || item.readToWrite == .different {
            matching = text("Die Datensatzkennungen passen nicht zusammen.", "The record identifiers do not match.")
        } else if item.hasLinkProblem || item.hasReportProblem {
            matching = text("Speicherung oder Zuordnung unklar.", "Storage or record matching is unclear.")
        } else {
            matching = nil
        }
        let scope: String?
        if item.hasUncertainReply {
            scope = text(
                "Ob eine Warnung ankam, ist hier nicht erfasst.",
                "This record cannot tell whether an alert reached you."
            )
        } else if item.basal == .error || item.bolus == .error {
            scope = text(
                "Trio kann bei diesem Fehler auch vor ungewisser Abgabe warnen. Das Protokoll erfasst keine Alarme.",
                "Trio may also warn of uncertain delivery for this error. This record does not show alerts."
            )
        } else {
            scope = nil
        }
        let notices = [matching, scope].compactMap { $0 }
        return HorizonSummary(
            headline: headline(item), basal: reply(item.basal), bolus: reply(item.bolus),
            caveat: notices.isEmpty ? nil : notices.joined(separator: " "), details: provenance(item)
        )
    }

    func reply(_ value: HorizonReply) -> String {
        switch value {
        case .unknown: return text("Unbekannt", "Unknown")
        case .pending: return text("Aufruf begonnen, Antwort offen", "Call started, no reply observed")
        case .notCalled: return text("Kein Aufruf erfasst", "No call recorded")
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
            return text("Die App erkannte eine Pumpenpause", "The app detected a pump suspension")
        case .manual:
            return text("Die App erkannte eine manuelle temporäre Basalrate", "The app detected a manual temporary basal rate")
        case .noCommand:
            return text("Kein automatischer Aufruf erfasst", "No automatic call recorded")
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
