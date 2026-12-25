#if TRIO_HORIZON
import Foundation

/// Newest first. The launch of a new loop cannot settle the preceding one's driver calls.
struct HorizonJournal: Equatable, Sendable {
    static let capacity = 12

    private(set) var records: [HorizonRecord] = []
    private(set) var hasOmissions = false
    private(set) var clockMovedBackwards = false

    mutating func receive(_ frame: HorizonFrame) {
        guard frame.run > 0 else {
            hasOmissions = true
            return
        }
        let newest = records.first?.id ?? 0
        if frame.run > newest {
            if frame.run - newest != 1 { hasOmissions = true }
            if records.first?.outcome == .inProgress { records[0].invalidate() }
            if case let .began(date) = frame.event,
               let previous = records.first?.startedAt, date < previous
            {
                clockMovedBackwards = true
            }
            records.insert(HorizonRecord(id: frame.run), at: 0)
            if records.count > Self.capacity {
                records.removeLast()
                hasOmissions = true
            }
        }
        // A late packet cannot recreate an evicted run or move it to the front.
        guard let index = records.firstIndex(where: { $0.id == frame.run }) else {
            hasOmissions = true
            return
        }
        records[index].receive(frame)
    }
}
#endif
