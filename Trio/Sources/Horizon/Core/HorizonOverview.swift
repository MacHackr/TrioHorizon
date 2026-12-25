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
    enum EarlierNotice: Equatable, Sendable {
        case uncertainty, unverifiedSignal, callError, incomplete
    }

    let latest: HorizonRecord?
    let earlier: [HorizonGroup]
    let earlierNotice: EarlierNotice?
    let hasOmissions: Bool
    let clockMovedBackwards: Bool

    init(_ journal: HorizonJournal, groupRepeats: Bool = false) {
        latest = journal.records.first
        hasOmissions = journal.hasOmissions
        clockMovedBackwards = journal.clockMovedBackwards
        let history = journal.records.dropFirst()
        // One short note above the full history. No inference that an earlier signal is current.
        if history.contains(where: \.hasUncertainReply) {
            earlierNotice = .uncertainty
        } else if history.contains(where: \.hasUnverifiedSignal) {
            earlierNotice = .unverifiedSignal
        } else if history.contains(where: { $0.outcome == .driverFailed }) {
            earlierNotice = .callError
        } else if history.contains(where: { $0.outcome == .incomplete }) {
            earlierNotice = .incomplete
        } else {
            earlierNotice = nil
        }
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
