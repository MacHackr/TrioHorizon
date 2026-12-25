import Foundation
import Testing
@testable import HorizonCore

private enum Sample: CaseIterable {
    case open, idle, basal, bolus, both
    case error, uncertain, waiting, paused, manual, broken, unsaved, copied, late, reportPending, reportFailed

    var events: [HorizonEvent] {
        let ready: [HorizonEvent] = [.created, .calculationReady]
        let automatic = ready + [.automatic]
        let plan = automatic + [.selected(.same)]
        let first = plan + [.calling(.basal), .returned(.basal)]
        let second: [HorizonEvent] = [.calling(.bolus), .returned(.bolus)]
        let finish: HorizonEvent = .finished(enacted: true)
        let success: [HorizonEvent] = [finish, .reported(.same, readToWrite: .same, uncertain: false)]
        let mark: HorizonEvent = .reported(.same, readToWrite: .notRead, uncertain: false)
        switch self {
        case .open: return ready + [.finished(enacted: false), .reported(.notObserved, readToWrite: .notRead, uncertain: false)]
        case .idle: return plan + success
        case .basal: return first + success
        case .bolus: return plan + second + success
        case .both: return first + second + success
        case .error, .uncertain:
            return first + [.calling(.bolus), .failed(uncertain: self == .uncertain), .reported(.same, readToWrite: .same, uncertain: self == .uncertain)]
        case .waiting: return first + [.calling(.bolus)]
        case .paused: return automatic + [.suspended, .finished(enacted: false), mark]
        case .manual: return automatic + [.manual, .failed(uncertain: false), mark]
        case .broken: return plan + [.returned(.basal)]
        case .unsaved:
            return [.created, .saveFailed, .calculationReady, .automatic, .selected(.different),
                    finish, .reported(.different, readToWrite: .same, uncertain: false)]
        case .copied: return plan + [finish, .reported(.same, readToWrite: .different, uncertain: false)]
        case .late: return plan + [finish, .reported(.different, readToWrite: .different, uncertain: false)]
        case .reportPending: return plan + [finish]
        case .reportFailed: return plan + [finish, .reported(.failed, readToWrite: .notRead, uncertain: false)]
        }
    }
}

private func history(_ samples: [Sample], ids: [UInt64]? = nil, step: Double = 300) -> HorizonJournal {
    var journal = HorizonJournal()
    for (offset, sample) in samples.enumerated() {
        let date = Date(timeIntervalSince1970: 1_800_000_000 + Double(offset) * step)
        let events: [HorizonEvent] = [.began(date)] + sample.events
        for (index, event) in events.enumerated() {
            journal.receive(.init(run: ids?[offset] ?? UInt64(offset + 1), index: index, event: event))
        }
    }
    return journal
}

@Suite("Optional history grouping")
struct HorizonOverviewTests {
    @Test func allOrderedPairsKeepAllEvidence() {
        let allowed: Set<Sample> = [.open, .idle, .basal, .bolus, .both]
        for first in Sample.allCases {
            for second in Sample.allCases {
                let source = history([first, second, .both])
                let view = HorizonOverview(source, groupRepeats: true)
                let merge = first == second && allowed.contains(first)
                #expect(view.earlier.count == (merge ? 1 : 2))
                #expect(view.latest?.id == 3)
                #expect(view.earlier.flatMap(\.records) == Array(source.records.dropFirst()))
                #expect((view.earlierNotice == .uncertainty) == (first == .uncertain || second == .uncertain))
                #expect(HorizonOverview(source).earlier.count == 2)
            }
        }
    }

    @Test func breaksAcrossClockChangesEqualTimeAndNumberGaps() {
        let examples = [
            history([.both, .both, .both], ids: [1, 3, 4]),
            history([.both, .both, .both], step: -1),
            history([.both, .both, .both], step: 0)
        ]
        for journal in examples { #expect(HorizonOverview(journal, groupRepeats: true).earlier.count == 2) }
        #expect(HorizonOverview(examples[0]).hasOmissions)
        #expect(HorizonOverview(examples[1]).clockMovedBackwards)
    }

    @Test func firstEvictionAndRestart() {
        let routine = Array(repeating: Sample.idle, count: 11)
        let retained = HorizonOverview(history([.uncertain] + routine), groupRepeats: true)
        #expect(retained.earlierNotice == .uncertainty && !retained.hasOmissions)
        #expect(retained.earlier.map { $0.records.count } == [10, 1])
        let evicted = HorizonOverview(history([.uncertain] + routine + [.idle]), groupRepeats: true)
        #expect(evicted.earlierNotice == nil && evicted.hasOmissions)
        #expect(evicted.earlier.map { $0.records.count } == [11])
        let empty = HorizonOverview(HorizonJournal())
        #expect(empty.latest == nil && empty.earlier.isEmpty && empty.earlierNotice == nil)
    }
}

@Suite("Legibility of uncertainty")
struct HorizonTextTests {
    @Test(arguments: ["de_DE", "en_US"])
    func repeatedCivilTimeIsDistinguishable(language: String) throws {
        for (place, start, step) in [
            ("Europe/Berlin", "2026-10-25T00:30:00Z", 3600),
            ("America/New_York", "2026-11-01T05:30:00Z", 3600),
            ("Australia/Lord_Howe", "2026-04-04T14:45:00Z", 1800)
        ] {
            let first = try #require(ISO8601DateFormatter().date(from: start))
            let second = first.addingTimeInterval(Double(step))
            let zone = try #require(TimeZone(identifier: place))
            let style = HorizonTimestamp(locale: Locale(identifier: language), timeZone: zone)
            var calendar = Calendar(identifier: .gregorian)
            calendar.timeZone = zone
            let fields: Set<Calendar.Component> = [.year, .month, .day, .hour, .minute, .second]
            #expect(calendar.dateComponents(fields, from: first) == calendar.dateComponents(fields, from: second))
            #expect(style.date(first) != style.date(second))
            let untimed = HorizonRecord(id: 1)
            #expect(style.label(untimed) == (language == "de_DE" ? "Lauf 1" : "Run 1"))
            var log = HorizonJournal()
            log.receive(.init(run: 1, index: 0, event: .began(first)))
            log.receive(.init(run: 2, index: 0, event: .began(second)))
            #expect(!log.clockMovedBackwards)
            #expect(style.label(log.records[0]).hasSuffix(style.date(second)))
            #expect(style.label(log.records[1]).hasSuffix(style.date(first)))
        }
    }

    @Test func germanAndEnglishFallbacks() {
        #expect(HorizonText(locale: Locale(identifier: "de_AT")) == .german)
        #expect(HorizonText(locale: Locale(identifier: "de-CH")) == .german)
        #expect(HorizonText(locale: Locale(identifier: "en_US")) == .english)
        #expect(HorizonText(locale: Locale(identifier: "fr")) == .english)
    }

    @Test func timeRefersToStartEvenWhenTheReplyArrivesLater() throws {
        let zone = try #require(TimeZone(identifier: "Europe/Berlin"))
        let start = Date(timeIntervalSince1970: 1_799_999_998)
        var record = HorizonRecord(id: 48)
        for language in ["de_DE", "en_US"] {
            let locale = Locale(identifier: language)
            let style = HorizonTimestamp(locale: locale, timeZone: zone)
            #expect(!style.label(record).contains("Start"))
        }
        let events: [HorizonEvent] = [.began(start), .created, .calculationReady, .automatic, .selected(.same),
                                      .calling(.basal), .returned(.basal), .calling(.bolus), .failed(uncertain: true),
                                      .reported(.same, readToWrite: .same, uncertain: true)]
        for (index, event) in events.enumerated() {
            record.receive(.init(run: 48, index: index, event: event))
            for language in ["de_DE", "en_US"] {
                let locale = Locale(identifier: language)
                let style = HorizonTimestamp(locale: locale, timeZone: zone)
                let prefix = language == "de_DE" ? "Lauf 48 · Start " : "Run 48 · Started "
                #expect(style.label(record) == prefix + style.date(start))
                #expect(!HorizonText(locale: locale).timeContext.isEmpty)
            }
        }
        #expect(record.bolus == .uncertainDelivery)
    }

    @Test func everyReplyHasItsOwnWords() {
        let replies: [HorizonReply] = [.unknown, .pending, .notCalled, .returned, .error, .uncertainDelivery]
        for copy in HorizonText.allCases {
            #expect(Set(replies.map(copy.reply)).count == replies.count)
            for condition in Sample.allCases {
                let row = history([condition]).records[0]
                let summary = copy.summary(row)
                #expect(summary.basal == copy.reply(row.basal))
                #expect(summary.bolus == copy.reply(row.bolus))
                let expected = row.hasLinkProblem || row.hasReportProblem || condition == .error || condition == .uncertain
                #expect((summary.caveat != nil) == expected)
                #expect(!summary.headline.isEmpty && !summary.details.isEmpty)
            }
        }
    }

    @Test func distinguishesDriverOutcomesFromDelivery() {
        let de = HorizonText.german
        let now = de.summary(history([.uncertain]).records[0])
        #expect(now.basal == "Rückkehr ohne Fehler" && now.bolus == "Abgabe laut Treiber ungewiss")
        #expect(de.reply(.notCalled) == "Kein Aufruf erfasst")
        #expect(de.summary(history([.idle]).records[0]).headline.contains("erfasst"))
        #expect(de.boundary.contains("weder eine Insulinabgabe noch deren Ausbleiben"))
        let en = HorizonText.english
        let interrupted = en.summary(history([.waiting]).records[0])
        #expect(interrupted.bolus == "Call started, no reply observed")
        #expect(en.reply(.notCalled) == "No call recorded")
        #expect(en.boundary.contains("cannot confirm or rule out insulin delivery"))
        let mismatch = de.summary(history([.copied]).records[0])
        #expect(mismatch.caveat != nil && mismatch.details.last?.contains("verschiedene Zeilen") == true)
    }

    @Test func warningReceiptIsOutsideBothUncertainCallResults() throws {
        for basal in [false, true] {
            for matched in [false, true] {
                let events: [HorizonEvent] = [
                    .began(Date()), .created, .calculationReady, .automatic, .selected(matched ? .same : .different),
                    .calling(basal ? .basal : .bolus), .failed(uncertain: true),
                    .reported(matched ? .same : .different, readToWrite: .same, uncertain: true)
                ]
                var item = HorizonRecord(id: 1)
                for (index, event) in events.enumerated() {
                    item.receive(.init(run: 1, index: index, event: event))
                }
                let message = try #require(HorizonText.german.summary(item).caveat)
                let english = try #require(HorizonText.english.summary(item).caveat)
                #expect(message.contains("Ob eine Warnung ankam, ist hier nicht erfasst."))
                #expect(english.contains("cannot tell whether an alert reached you"))
                #expect(message.contains("Datensatzkennungen") == !matched)
                #expect(english.contains("identifiers") == !matched)
                #expect(item.hasUncertainReply)
            }
        }
        #expect(HorizonText.german.summary(history([.both]).records[0]).caveat == nil)
    }

    @Test func genericErrorCanCoincideWithAlertAndMatchingProblem() throws {
        let events: [HorizonEvent] = [
            .began(Date()), .created, .calculationReady, .automatic, .selected(.different),
            .calling(.basal), .failed(uncertain: false), .reported(.different, readToWrite: .same, uncertain: false)
        ]
        var item = HorizonRecord(id: 1)
        for (index, event) in events.enumerated() {
            item.receive(.init(run: 1, index: index, event: event))
        }
        let message = try #require(HorizonText.german.summary(item).caveat)
        #expect(message.contains("Datensatzkennungen") && message.contains("keine Alarme"))
        let english = try #require(HorizonText.english.summary(item).caveat)
        #expect(english.contains("identifiers") && english.contains("does not show alerts"))
        #expect(!item.hasUncertainReply && item.basal == .error)
    }
}

@Suite("Context survives without guessing a command")
struct HorizonContextTests {
    private let t0 = Date(timeIntervalSince1970: 1_800_000_000)

    @Test func allSubsetsWithAndWithoutUncertainty() {
        for explicit in [false, true] {
            let path: [HorizonEvent] = [
                .began(t0), .created, .calculationReady, .automatic, .selected(.same),
                .calling(.basal), .returned(.basal), .calling(.bolus), .failed(uncertain: explicit),
                .reported(.same, readToWrite: .same, uncertain: explicit)
            ]
            var flagged = 0
            var invalid = 0
            for mask in 0 ..< (1 << path.count) {
                var item = HorizonRecord(id: 1)
                for i in path.indices where mask & (1 << i) != 0 {
                    item.receive(.init(run: 1, index: i, event: path[i]))
                }
                let hasGap = mask & (mask + 1) != 0
                let received = explicit && mask & ((1 << 8) | (1 << 9)) != 0
                #expect(item.hasUnverifiedSignal == (hasGap && received))
                #expect(item.hasUncertainReply == (!hasGap && received))
                if hasGap {
                    invalid += 1
                    #expect(item.outcome == .incomplete)
                    #expect(item.basal == .unknown && item.bolus == .unknown)
                    for text in HorizonText.allCases {
                        #expect((text.summary(item).caveat != nil) == received)
                    }
                }
                if item.hasUnverifiedSignal { flagged += 1 }
            }
            #expect(invalid == 1013)
            #expect(flagged == (explicit ? 766 : 0))
        }
    }

    @Test func contradictionDoesNotPromoteOrEraseAnUnverifiedSignal() {
        var journal = history([.uncertain])
        journal.receive(.init(run: 1, index: 2, event: .manual))
        let entry = journal.records[0]
        #expect(!entry.hasUncertainReply && entry.hasUnverifiedSignal)
        #expect(HorizonText.german.summary(entry).caveat?.contains("Unbestätigter Hinweis") == true)
        #expect(HorizonOverview(journal).earlierNotice == nil)
        journal.receive(.init(run: 2, index: 0, event: .began(t0.addingTimeInterval(300))))
        #expect(HorizonOverview(journal).earlierNotice == .unverifiedSignal)
        var broken = history([.broken]).records[0]
        broken.receive(.init(run: 99, index: 5, event: .failed(uncertain: true)))
        #expect(!broken.hasUnverifiedSignal)
    }

    @Test func previousGenericErrorsAndGapsHaveDistinctNonCurrentDescriptions() {
        #expect(HorizonOverview(history([.error, .idle])).earlierNotice == .callError)
        #expect(HorizonOverview(history([.waiting, .idle])).earlierNotice == .incomplete)
        #expect(HorizonOverview(history([.broken, .error, .idle])).earlierNotice == .callError)
        #expect(HorizonOverview(history([.uncertain, .error, .idle])).earlierNotice == .uncertainty)
        #expect(HorizonOverview(history([.idle, .error])).earlierNotice == nil)
        for text in HorizonText.allCases {
            let notices: [HorizonOverview.EarlierNotice] = [.uncertainty, .unverifiedSignal, .callError, .incomplete]
            #expect(Set(notices.map(text.earlier)).count == notices.count)
        }
    }
}
