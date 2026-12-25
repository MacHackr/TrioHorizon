#if TRIO_HORIZON
import Foundation

/// A grouping is only about identical *driver replies*. It says nothing about identical plans or doses.
struct HorizonGroup: Identifiable, Equatable, Sendable {
    let newest: HorizonRecord
    fileprivate(set) var others: [HorizonRecord] = []
    var id: UInt64 { newest.id }
    var records: [HorizonRecord] { [newest] + others }
}

struct HorizonOverview: Equatable, Sendable {
    let latest: HorizonRecord?
    let earlier: [HorizonGroup]
    let earlierUncertainty: Bool
    let hasOmissions: Bool
    let clockMovedBackwards: Bool

    init(_ journal: HorizonJournal, groupRepeats: Bool = false) {
        latest = journal.records.first
        hasOmissions = journal.hasOmissions
        clockMovedBackwards = journal.clockMovedBackwards
        let history = journal.records.dropFirst()
        earlierUncertainty = history.contains(where: \.hasUncertainReply)
        var groups: [HorizonGroup] = []
        for record in history {
            if groupRepeats, !journal.clockMovedBackwards, let previous = groups.last,
               Self.canGroup(older: record, newer: previous.others.last ?? previous.newest)
            {
                groups[groups.count - 1].others.append(record)
            } else {
                groups.append(HorizonGroup(newest: record))
            }
        }
        earlier = groups
    }

    private static func canGroup(older: HorizonRecord, newer: HorizonRecord) -> Bool {
        guard newer.id > older.id, newer.id - older.id == 1,
              let before = older.startedAt, let after = newer.startedAt, before < after,
              routine(older), routine(newer)
        else { return false }
        return older.outcome == newer.outcome && older.basal == newer.basal && older.bolus == newer.bolus
    }

    private static func routine(_ item: HorizonRecord) -> Bool {
        guard !item.hasLinkProblem, !item.hasReportProblem else { return false }
        switch item.outcome {
        case .noCommand, .returned:
            return item.link == .same && item.mark == .same && item.readToWrite == .same
        case .calculationOnly:
            return item.link == .notRead && item.mark == .notObserved
        default:
            return false
        }
    }
}
#endif
