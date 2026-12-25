import Foundation
import Testing
@testable import HorizonCore

@Suite("Open-loop accessible status") struct HorizonIndicatorTests {
    @Test("The current ring issue adds one phrase in the matching language")
    func localPhrases() {
        for name in ["de", "de_DE", "de-CH", "de_AT"] {
            let actual = HorizonText.openLoopStatus("Basis", hasDeviceIssue: true, locale: Locale(identifier: name))
            #expect(actual == "Basis, Hinweis zu Pumpe oder Glukosedaten")
        }
        for name in ["en", "en_US", "en-GB", "en_CA"] {
            let actual = HorizonText.openLoopStatus("Base", hasDeviceIssue: true, locale: Locale(identifier: name))
            #expect(actual == "Base, pump or glucose data notice")
        }
    }

    @Test("No affirmative health claim or mixed-language fallback")
    func unchanged() {
        for name in ["de_DE", "en_GB", "es_MX", "zh-Hant", "fr_CA", "it_IT", ""] {
            let locale = Locale(identifier: name)
            #expect(HorizonText.openLoopStatus("X", hasDeviceIssue: false, locale: locale) == "X")
        }
        for name in ["es_MX", "zh-Hant", "fr_CA", "it_IT", ""] {
            #expect(HorizonText.openLoopStatus("X", hasDeviceIssue: true, locale: Locale(identifier: name)) == "X")
        }
    }
}
