import Foundation

// A finite fault model at the observation boundary. No app, hardware or physical model.
private struct Path {
    let events: [HorizonEvent]
    let outcome: HorizonRecord.Outcome
    let basal: HorizonReply
    let bolus: HorizonReply

    init(
        _ events: [HorizonEvent], _ outcome: HorizonRecord.Outcome,
        _ basal: HorizonReply = .notCalled, _ bolus: HorizonReply = .notCalled
    ) {
        self.events = events
        self.outcome = outcome
        self.basal = basal
        self.bolus = bolus
    }

    func frames(_ run: UInt64) -> [HorizonFrame] {
        events.enumerated().map { HorizonFrame(run: run, index: $0.offset, event: $0.element) }
    }
}

private func paths() -> [Path] {
    let start: [HorizonEvent] = [.began(Date(timeIntervalSince1970: 1_800_000_000))]
    let ready = start + [.created, .calculationReady]
    let automatic = ready + [.automatic]
    let plan = automatic + [.selected(.same)]
    let basal = plan + [.calling(.basal), .returned(.basal)]
    let bolus: [HorizonEvent] = [.calling(.bolus), .returned(.bolus)]
    let success: [HorizonEvent] = [.finished(enacted: true), .reported(.same, readToWrite: .same, uncertain: false)]
    let failed: HorizonEvent = .failed(uncertain: false)
    let skipped: HorizonEvent = .finished(enacted: false)
    let markOnly: HorizonEvent = .reported(.same, readToWrite: .notRead, uncertain: false)
    var cases = [
        Path(start + [failed, .reported(.noCreation, readToWrite: .notRead, uncertain: false)], .calculationFailed),
        Path(start + [.created, failed, markOnly], .calculationFailed),
        Path(ready + [skipped, .reported(.notObserved, readToWrite: .notRead, uncertain: false)], .calculationOnly),
        Path(automatic + [failed, .reported(.noRow, readToWrite: .notRead, uncertain: false)], .preparationFailed),
        Path(automatic + [.manual, failed, markOnly], .manual),
        Path(automatic + [.suspended, skipped, markOnly], .suspended),
        Path(plan + success, .noCommand),
        Path(basal + success, .returned, .returned),
        Path(plan + bolus + success, .returned, .notCalled, .returned),
        Path(basal + bolus + success, .returned, .returned, .returned),
        Path(basal + [.finished(enacted: true), .reported(.same, readToWrite: .different, uncertain: false)], .returned, .returned),
        Path(plan + [.finished(enacted: true), .reported(.failed, readToWrite: .notRead, uncertain: false)], .noCommand),
        Path(automatic + [.selected(.missing), .finished(enacted: true), .reported(.missingID, readToWrite: .same, uncertain: false)],
             .noCommand),
        Path(start + [.created, .saveFailed, .calculationReady, .automatic, .selected(.different),
                      .finished(enacted: true), .reported(.different, readToWrite: .same, uncertain: false)], .noCommand)
    ]
    for uncertain in [false, true] {
        let reply: HorizonReply = uncertain ? .uncertainDelivery : .error
        let error: [HorizonEvent] = [.failed(uncertain: uncertain), .reported(.same, readToWrite: .same, uncertain: uncertain)]
        cases.append(Path(plan + [.calling(.basal)] + error, .driverFailed, reply))
        cases.append(Path(plan + [.calling(.bolus)] + error, .driverFailed, .notCalled, reply))
        cases.append(Path(basal + [.calling(.bolus)] + error, .driverFailed, .returned, reply))
    }
    return cases
}

private func reduce(_ stream: [HorizonFrame], run: UInt64 = 1) -> HorizonRecord {
    stream.reduce(into: HorizonRecord(id: run)) { $0.receive($1) }
}

private func rejected(_ record: HorizonRecord) -> Bool {
    record.outcome == .incomplete && record.basal == .unknown && record.bolus == .unknown
        && record.mark == .pending && record.link == .notRead && record.readToWrite == .notRead
}

private struct Campaign {
    var counts: [String: Int] = [:]

    mutating func check(_ name: String, _ ok: Bool) {
        precondition(ok, "Unexpected result in \(name) after \(counts[name] ?? 0) instances")
        counts[name, default: 0] += 1
    }

    mutating func damage(_ path: Path) {
        let stream = path.frames(1)
        let full = reduce(stream)
        let count = stream.count
        check("intact", full.outcome == path.outcome && full.basal == path.basal && full.bolus == path.bolus
            && full.mark != .pending)

        // All subsets in original order. Keep the sender's numbering, even when a frame is lost.
        for mask in 0 ..< (1 << count) - 1 {
            let packets = stream.filter { mask & (1 << $0.index) != 0 }
            let record = reduce(packets)
            if packets.count != (packets.last?.index ?? -1) + 1 {
                check("detectedGaps", rejected(record))
            } else if packets.isEmpty {
                check("empty", record.outcome == .inProgress && record.basal == .unknown && record.bolus == .unknown)
            } else if packets.count == count - 1 {
                check("missingFinalReport", record.mark == .pending && record.outcome == path.outcome
                    && record.basal == path.basal && record.bolus == path.bolus)
            } else {
                var expected: [HorizonCommand: HorizonReply] = [:]
                for packet in packets {
                    switch packet.event {
                    case let .calling(command): expected[command] = .pending
                    case let .returned(command): expected[command] = .returned
                    default: break
                    }
                }
                check("openPrefixes", record.outcome == .inProgress && record.mark == .pending
                    && record.basal == expected[.basal, default: .unknown]
                    && record.bolus == expected[.bolus, default: .unknown])
            }
        }

        for i in stream.indices {
            for j in i + 1 ..< count {
                var reordered = stream
                reordered.swapAt(i, j)
                check("transpositions", rejected(reduce(reordered)))
            }
            for j in i + 1 ... count {
                var duplicate = stream
                duplicate.insert(stream[i], at: j)
                check("exactDuplicates", reduce(duplicate) == full)
                let conflict = HorizonFrame(run: 1, index: i, event: stream[i].event == .manual ? .automatic : .manual)
                duplicate[j] = conflict
                check("conflictingDuplicates", rejected(reduce(duplicate)))
            }
            var foreign = stream
            foreign.insert(HorizonFrame(run: 99, index: i, event: .manual), at: i)
            check("otherRunAtRecord", reduce(foreign) == full)
            // Corrupt one indication or both, and keep the interval before the report visible.
            if case let .failed(uncertain) = stream[i].event, path.outcome == .driverFailed {
                let last = count - 1
                guard case let .reported(mark, relation, repeated) = stream[last].event else {
                    preconditionFailure("missing report in the intact example")
                }
                precondition(uncertain == repeated && i + 1 == last)
                var exitOnly = stream
                exitOnly[i] = HorizonFrame(run: 1, index: i, event: .failed(uncertain: !uncertain))
                let interim = reduce(Array(exitOnly.dropLast()))
                check("wrongBeforeReport", interim.outcome == .driverFailed
                    && interim.hasUncertainReply != full.hasUncertainReply)
                let after = reduce(exitOnly)
                check("exitMismatch", rejected(after) && after.hasUnverifiedSignal)
                var reportOnly = stream
                reportOnly[last] = HorizonFrame(run: 1, index: last,
                    event: .reported(mark, readToWrite: relation, uncertain: !repeated))
                let conflict = reduce(reportOnly)
                check("reportMismatch", rejected(conflict) && conflict.hasUnverifiedSignal)
                if !uncertain {
                    check("spuriousUnverifiedReport", conflict.hasUnverifiedSignal)
                    check("spuriousUnverifiedExit", after.hasUnverifiedSignal)
                }
                exitOnly[last] = reportOnly[last]
                let changed = reduce(exitOnly)
                check("undetectedJointChanges", changed.outcome == .driverFailed
                    && changed.hasUncertainReply != full.hasUncertainReply)
            }
        }
    }

    mutating func overlap(_ previous: Path, _ next: Path) {
        let a = previous.frames(1)
        let b = next.frames(2)
        let last = a[a.count - 1]
        let end = [reduce(b, run: 2), reduce(a)]
        for split in 0 ... b.count {
            var journal = HorizonJournal()
            for item in a.dropLast() { journal.receive(item) }
            for item in b.prefix(split) { journal.receive(item) }
            journal.receive(last)
            for item in b.dropFirst(split) { journal.receive(item) }
            check("interleavedReports", journal.records == end && !journal.hasOmissions)
        }
        // Every missing execution end followed by a newer run is permanently incomplete.
        for n in 1 ..< a.count - 1 {
            var journal = HorizonJournal()
            for item in a.prefix(n) { journal.receive(item) }
            for item in b { journal.receive(item) }
            for item in a.dropFirst(n) { journal.receive(item) }
            check("interruptedRuns", journal.records.count == 2 && journal.records.first == end.first
                && rejected(journal.records[1]))
        }
    }
}

@main
struct Stress {
    static func main() throws {
        var campaign = Campaign()
        let examples = paths()
        for path in examples {
            campaign.damage(path)
            for next in examples { campaign.overlap(path, next) }
        }
        let restart = HorizonJournal()
        campaign.check("emptyAfterRestart", restart.records.isEmpty && !restart.hasOmissions)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .prettyPrinted]
        FileHandle.standardOutput.write(try encoder.encode(campaign.counts))
    }
}
