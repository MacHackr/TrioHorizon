#if TRIO_HORIZON && targetEnvironment(simulator)
import SwiftUI
import Testing
import UIKit
@testable import Trio

@Suite("Horizon simulator panel")
struct HorizonPanelTests {
    private var sample: HorizonJournal {
        let events: [HorizonEvent] = [
            .began(Date(timeIntervalSince1970: 1_800_000_000)), .created, .calculationReady, .automatic,
            .selected(.same), .calling(.basal), .returned(.basal), .calling(.bolus),
            .failed(uncertain: true), .reported(.different, readToWrite: .different, uncertain: true)
        ]
        var journal = HorizonJournal()
        for (index, event) in events.enumerated() {
            journal.receive(.init(run: 1, index: index, event: event))
        }
        return journal
    }

    @MainActor private func height(_ expanded: Bool, language: String, size: DynamicTypeSize) -> CGFloat {
        let view = HorizonLoopPanel(journal: sample, initiallyExpanded: expanded)
            .environment(\.locale, Locale(identifier: language))
            .dynamicTypeSize(size)
        let host = UIHostingController(rootView: view)
        host.loadViewIfNeeded()
        let measured = host.sizeThatFits(in: CGSize(width: 320, height: 10000))
        #expect(measured.width <= 321)
        #expect(measured.height.isFinite && measured.height > 0 && measured.height < 10000)
        return measured.height
    }

    @Test("Expanding reveals content and the panel grows with Dynamic Type", arguments: ["de_DE", "en_US"])
    @MainActor func narrowLayout(language: String) {
        let collapsed = height(false, language: language, size: .large)
        let open = height(true, language: language, size: .large)
        let accessible = height(true, language: language, size: .accessibility5)
        #expect(open > collapsed)
        #expect(accessible > open)
    }
}
#endif
