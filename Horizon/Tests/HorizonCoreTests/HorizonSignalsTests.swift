import Foundation
import Testing
@testable import HorizonCore

@Suite("Unattributed driver observations")
struct HorizonSignalsTests {
    @Test func lastPerChannelAndNoImplicitResolution() {
        var signals = HorizonSignals()
        #expect(signals.recent.isEmpty)
        let first = Date(timeIntervalSince1970: 3600)
        let next = first.addingTimeInterval(60)
        signals.receive(HorizonSignal(.driverError, at: first))
        signals.receive(HorizonSignal(.deviceStatus, at: next))
        signals.receive(HorizonSignal(.deviceStatus, at: next))
        #expect(signals.recent.map(\.source) == [.deviceStatus, .driverError])
        #expect(!signals.clockMovedBackwards)
        signals.receive(HorizonSignal(.driverError, at: first))
        #expect(signals.clockMovedBackwards)
        #expect(signals.recent.map(\.received) == [first, next])
        #expect(signals.recent.count == 2)
        #expect(HorizonSignals().recent.isEmpty)
    }

    @Test func observationsAreNotCountsOrClaimsAboutOneCommand() {
        var signals = HorizonSignals()
        for index in 0 ..< 1000 {
            signals.receive(HorizonSignal(index.isMultiple(of: 2) ? .driverError : .deviceStatus,
                                          at: Date(timeIntervalSince1970: Double(index))))
        }
        #expect(signals.recent.count == 2)
        #expect(signals.recent.map(\.received) == [Date(timeIntervalSince1970: 999), Date(timeIntervalSince1970: 998)])
        let copy = HorizonText.german
        #expect(copy.signalScope.contains("Keine Zuordnung"))
        #expect(copy.signalScope.contains("denselben Vorgang"))
        #expect(copy.reply(.error).contains("Abgabe offen"))
        #expect(copy.reply(.error) != copy.reply(.uncertainDelivery))
        #expect(copy.source(.driverError) != copy.source(.deviceStatus))
    }

    @Test func invalidClockDoesNotInventAReceiptTime() {
        let signal = HorizonSignal(.driverError, at: Date(timeIntervalSince1970: Double.nan))
        #expect(signal.received == nil)
        #expect(signal.source == .driverError)
    }
}
