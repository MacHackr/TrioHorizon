#if TRIO_HORIZON
import SwiftUI

/// The panel only receives a value snapshot. It has no reference to a manager, driver or context.
struct HorizonLoopPanel: View {
    let journal: HorizonJournal
    let signals: HorizonSignals
    @Environment(\.locale) private var locale
    @State private var expanded: Bool
    @State private var showHistory = false
    @State private var groupRepeats = false

    private var copy: HorizonText { HorizonText(locale: locale) }

    init(journal: HorizonJournal, signals: HorizonSignals = HorizonSignals(), initiallyExpanded: Bool = false) {
        self.journal = journal
        self.signals = signals
        _expanded = State(initialValue: initiallyExpanded)
    }

    var body: some View {
        DisclosureGroup(isExpanded: $expanded) {
            if expanded {
                content(HorizonOverview(journal, groupRepeats: groupRepeats))
            }
        } label: {
            VStack(alignment: .leading, spacing: 4) {
                Text(verbatim: copy.text("Loop-Protokoll", "Loop record")).font(.headline)
                Text(verbatim: "Trio Horizon · Simulation")
                    .font(.subheadline)
            }
            .foregroundStyle(.primary)
            .frame(minHeight: 44, alignment: .leading)
            .accessibilityElement(children: .combine)
        }
        .padding(14)
        .background(Color.secondary.opacity(0.09), in: RoundedRectangle(cornerRadius: 16))
        .accessibilityIdentifier("horizon.panel")
        .privacySensitive()
    }

    private func content(_ view: HorizonOverview) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(verbatim: copy.boundary).font(.subheadline).bold()
            if !signals.recent.isEmpty {
                separateSignals
                Divider()
            }
            if let latest = view.latest {
                VStack(alignment: .leading, spacing: 6) {
                    Text(verbatim: copy.text("Zuletzt beobachtet", "Last observed")).font(.headline)
                    Text(verbatim: stamp(latest)).font(.subheadline).monospacedDigit()
                }
                .accessibilityElement(children: .combine)
                .accessibilityAddTraits(.isHeader)
                entry(latest)
            } else {
                Text(verbatim: copy.empty)
            }
            if let earlier = view.earlierNotice { notice(copy.earlier(earlier)) }
            if view.clockMovedBackwards { notice(copy.clock) }
            if view.hasOmissions { notice(copy.omissions) }
            if !view.earlier.isEmpty { history(view) }
            Divider()
            Text(verbatim: copy.session).font(.footnote)
            Text(verbatim: copy.text(
                "Die übrige Trio-Ansicht kann eine andere Berechnung zeigen. Nur zur Forschung.",
                "The rest of the Trio view may show another calculation. For research only."
            ))
            .font(.footnote)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.top, 8)
        .fixedSize(horizontal: false, vertical: true)
    }

    private var separateSignals: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(verbatim: copy.signalHeading).font(.headline).accessibilityAddTraits(.isHeader)
            Text(verbatim: copy.signalScope).font(.subheadline)
            ForEach(signals.recent) { signal in
                reply(copy.source(signal.source), value: signal.received.map(formattedDate)
                    ?? copy.text("Empfangszeit unbekannt", "Receipt time unknown"))
            }
            if signals.clockMovedBackwards {
                notice(copy.text("Uhrsprung zwischen den Meldungen.", "Clock moved backwards between reports."))
            }
        }
    }

    private func entry(_ item: HorizonRecord) -> some View {
        let summary = copy.summary(item)
        return VStack(alignment: .leading, spacing: 12) {
            Text(verbatim: summary.headline).font(.body).bold()
            reply(copy.basalLabel, value: summary.basal)
            reply(copy.bolusLabel, value: summary.bolus)
            if let caveat = summary.caveat { notice(caveat) }
            DisclosureGroup {
                VStack(alignment: .leading, spacing: 8) {
                    ForEach(summary.details, id: \.self) { detail in
                        Text(verbatim: detail).font(.subheadline)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            } label: {
                Text(verbatim: copy.text("Zuordnung der Berechnung", "Calculation matching"))
                    .font(.subheadline).frame(minHeight: 44)
            }
        }
        .id(item.id)
    }

    private func reply(_ name: String, value: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(verbatim: name).font(.subheadline).bold()
            Text(verbatim: value).font(.body)
        }
        .accessibilityElement(children: .combine)
    }

    private func notice(_ message: String) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 8) {
            Image(systemName: "info.circle").accessibilityHidden(true)
            Text(verbatim: message).font(.subheadline).bold()
        }
    }

    private func history(_ view: HorizonOverview) -> some View {
        DisclosureGroup(isExpanded: $showHistory) {
            VStack(alignment: .leading, spacing: 8) {
                if journal.records.count > 2, !view.clockMovedBackwards {
                    Toggle(isOn: $groupRepeats) {
                        Text(verbatim: copy.text("Wiederholungen bündeln", "Group repeated replies"))
                    }
                    .frame(minHeight: 44)
                    if groupRepeats {
                        Text(verbatim: copy.text(
                            "Gruppiert werden nur gleiche Rückmeldungen. Die Berechnungen können verschieden sein.",
                            "Only matching replies are grouped. The calculations can differ."
                        ))
                        .font(.footnote)
                    }
                }
                ForEach(view.earlier) { group in
                    Divider()
                    if group.others.isEmpty {
                        pastEntry(group.newest)
                    } else {
                        DisclosureGroup {
                            ForEach(group.records) { pastEntry($0) }
                        } label: {
                            VStack(alignment: .leading, spacing: 4) {
                                let count = group.records.count
                                Text(verbatim: copy.text("\(count) gleiche Aufrufmuster", "\(count) matching call patterns"))
                                    .font(.headline)
                                Text(verbatim: stamp(group.newest)).font(.footnote)
                            }
                            .frame(minHeight: 44)
                            .accessibilityElement(children: .combine)
                        }
                    }
                }
            }
        } label: {
            Text(verbatim: copy.text("Frühere Läufe dieser Sitzung", "Earlier runs in this session"))
                .font(.headline).frame(minHeight: 44)
        }
        .accessibilityIdentifier("horizon.history")
    }

    private func pastEntry(_ record: HorizonRecord) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(verbatim: stamp(record))
                .font(.subheadline).bold().monospacedDigit().accessibilityAddTraits(.isHeader)
            entry(record)
        }
        .padding(.vertical, 8)
    }

    private func stamp(_ item: HorizonRecord) -> String {
        let label = copy.text("Lauf \(item.id)", "Run \(item.id)")
        guard let date = item.startedAt else { return label }
        return label + " · " + formattedDate(date)
    }

    private func formattedDate(_ date: Date) -> String {
        let format = Date.FormatStyle.dateTime.year().month(.abbreviated).day().hour().minute().second().locale(locale)
        return date.formatted(format)
    }
}
#endif
