import Foundation
import Testing
@testable import HorizonCore

@Suite("Accessible status and error time") struct HorizonIndicatorTests {
    @Test("The time belongs to the status update without guessing the error source")
    func errorTime() {
        for language in ["de", "de_AT", "de-CH"] {
            #expect(HorizonText.errorHeading(at: "00:01", locale: Locale(identifier: language)) ==
                "Fehler · im Status erfasst um 00:01")
        }
        for language in ["en", "en_US", "en-GB"] {
            #expect(HorizonText.errorHeading(at: "9:01 AM", locale: Locale(identifier: language)) ==
                "Error · added to status at 9:01 AM")
        }
    }

    @Test("Keep the original localized heading in unreviewed languages")
    func unreviewedLocale() {
        for language in ["es_MX", "zh-Hant", "fr_CA", "it_IT", ""] {
            #expect(HorizonText.errorHeading(at: "12:04", locale: Locale(identifier: language)) == nil)
        }
    }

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
