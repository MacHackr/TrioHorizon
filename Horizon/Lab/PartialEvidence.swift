import Foundation

#if TRIO_HORIZON
/// H11 only. Collect what reaches the observer *after* the injected losses.
/// The laboratory submits one case at a time. This never runs in the app.
final class PartialCapture: @unchecked Sendable {
    static let shared = PartialCapture()
    private let lock = NSLock()
    private var symbols = ""

    func observe(_ event: HorizonEvent) {
        lock.withLock {
            switch event {
            case .began: symbols = ""
            case .selected: symbols += "+"
            case .calling(.basal): symbols += "b"
            case .returned(.basal): symbols += "B"
            case .calling(.bolus): symbols += "o"
            case .returned(.bolus): symbols += "O"
            case .finished(true): symbols += "S"
            case .finished(false): symbols += "-"
            case let .failed(uncertain): symbols += uncertain ? "U" : "E"
            default: break
            }
        }
    }

    func observe(_ flags: HorizonInvocations) {
        lock.withLock {
            if flags.basal { symbols += "x" }
            if flags.bolus { symbols += "y" }
        }
    }

    var observation: String { lock.withLock { symbols } }
}
#else
/// H11 standalone analysis. No access to cases, injected failures, driver, recorder or app.
/// Inputs start at the successful read. Only omissions are allowed, never additions.
struct PartialEvidence {
    let markers: String
    let end: Character

    init?(_ word: String) {
        guard word.first == "+", let last = word.last, "SEU".contains(last) else { return nil }
        end = last
        let sites = String(word.dropFirst().dropLast())
        // Every possible input is a subsequence of this order, without duplicates.
        guard String("bBoOxy".filter { sites.contains($0) }) == sites else { return nil }
        markers = sites
    }

    typealias Pair = [String?]

    var direct: Pair {
        [markers.contains("B") ? "returned" : nil, markers.contains("O") ? "returned" : nil]
    }

    func resolved(otherFailurePossible: Bool) -> Pair? {
        let basalSeen = markers.contains { "bBx".contains($0) }
        let bolusSeen = markers.contains { "oOy".contains($0) }
        if end == "S" {
            return [basalSeen ? "returned" : nil, bolusSeen ? "returned" : nil]
        }

        // If both steps ran, the earlier one necessarily returned normally.
        let basal: String? = markers.contains("B") || (basalSeen && bolusSeen) ? "returned" : nil
        if otherFailurePossible {
            return [basal, direct[1]]
        }
        // A normal return from the last possible call contradicts the strict failure model.
        guard !markers.contains("O") else { return nil }
        // If this error must be a driver failure, seeing the second step or a
        // normal first return is enough to identify its source, even if the second
        // step is entirely hidden. Never apply this to errors of unknown origin.
        let error = end == "U" ? "uncertainDelivery" : "error"
        return [basal, bolusSeen || markers.contains("B") ? error : nil]
    }
}

@main
struct PartialProbe {
    static func main() throws {
        let words = try JSONDecoder().decode([String].self, from: FileHandle.standardInput.readDataToEndOfFile())
        var outputs: [String: [String: PartialEvidence.Pair]] = [:]
        for word in words {
            guard let evidence = PartialEvidence(word) else { continue }
            outputs[word] = ["direct": evidence.direct]
            outputs[word]?["E"] = evidence.resolved(otherFailurePossible: false)
            outputs[word]?["W"] = evidence.resolved(otherFailurePossible: true)
        }
        FileHandle.standardOutput.write(try JSONEncoder().encode(outputs))
    }
}
#endif
