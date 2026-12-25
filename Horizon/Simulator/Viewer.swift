#if !os(iOS) || !targetEnvironment(simulator) || !TRIO_HORIZON
#error("The Horizon viewer requires an iOS simulator and TRIO_HORIZON.")
#endif
import SwiftUI

/// Standalone visual inspection only. The viewer has no link to the Trio application.
@main
struct HorizonViewer: App {
    var body: some Scene {
        WindowGroup {
            ViewerScreen()
                .environment(\.timeZone, TimeZone(identifier: "Europe/Berlin") ?? .current)
        }
    }
}

private struct ViewerScreen: View {
    @Environment(\.locale) private var locale
    @State private var selected = ViewerSample.ID.task(46)
    @State private var compact = false

    private var copy: HorizonText { HorizonText(locale: locale) }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    Text(verbatim: copy.text(
                        "Synthetische Beispiele · Berliner Zeit. Keine Verbindung zu einer Pumpe. Nur zur Forschung.",
                        "Synthetic examples · Berlin time. No pump connection. For research only."
                    ))
                    .font(.subheadline)
                    catalogue
                    if let sample = ViewerSample.all.first(where: { $0.id == selected }) {
                        if sample.compactRecord != nil {
                            Toggle(isOn: $compact) {
                                Text(verbatim: copy.text("Kurzansicht", "Compact view"))
                            }
                            .frame(minHeight: 44)
                            .accessibilityIdentifier("viewer.compact")
                        } else {
                            Text(verbatim: copy.text(
                                "Zusatzbeispiel · nur mit Kontext",
                                "Additional example · context required"
                            ))
                            .font(.subheadline).bold()
                        }
                        display(sample).id(sample.id)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding()
            }
            .navigationTitle(Text(verbatim: "Trio Horizon"))
        }
        .tint(.primary)
    }

    private var catalogue: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(verbatim: copy.text("Beispiel", "Example")).font(.subheadline).bold()
            Picker(selection: $selected) {
                ForEach(ViewerSample.all) { sample in
                    Text(verbatim: sample.id.title(copy)).tag(sample.id)
                }
            } label: {
                Text(verbatim: copy.text("Beispiel wählen", "Choose example"))
            }
            .pickerStyle(.menu)
            .frame(minHeight: 44)
            .accessibilityIdentifier("viewer.example")
        }
    }

    @ViewBuilder private func display(_ sample: ViewerSample) -> some View {
        if compact, let record = sample.compactRecord {
            CompactPanel(record: record)
        } else {
            HorizonLoopPanel(journal: sample.journal, signals: sample.signals, initiallyExpanded: true)
        }
    }
}

/// For a paired design review. No claim that less information improves comprehension.
private struct CompactPanel: View {
    let record: HorizonRecord
    @Environment(\.locale) private var locale
    @Environment(\.timeZone) private var timeZone

    var body: some View {
        let copy = HorizonText(locale: locale)
        let summary = copy.summary(record)
        let timestamp = HorizonTimestamp(locale: locale, timeZone: timeZone)
        return VStack(alignment: .leading, spacing: 14) {
            Text(verbatim: copy.text("Loop-Protokoll", "Loop record"))
                .font(.headline).accessibilityAddTraits(.isHeader)
            Text(verbatim: "Trio Horizon · Simulation").font(.subheadline)
            Text(verbatim: copy.boundary).font(.subheadline).bold()
            Text(verbatim: timestamp.label(record)).font(.subheadline).monospacedDigit()
            Text(verbatim: copy.timeContext).font(.subheadline)
            reply(copy.basalLabel, summary.basal)
            reply(copy.bolusLabel, summary.bolus)
            if let caveat = summary.caveat { Text(verbatim: caveat).font(.subheadline).bold() }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .fixedSize(horizontal: false, vertical: true)
        .padding(14)
        .background(Color.secondary.opacity(0.09), in: RoundedRectangle(cornerRadius: 16))
        .accessibilityIdentifier("viewer.short")
        .privacySensitive()
    }

    private func reply(_ name: String, _ value: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(verbatim: name).font(.subheadline).bold()
            Text(verbatim: value).font(.body)
        }
        .accessibilityElement(children: .combine)
    }
}
