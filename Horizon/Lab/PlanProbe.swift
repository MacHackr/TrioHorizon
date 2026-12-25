import Foundation
@testable import Trio

// No pump types here. Retain the presence of the two branches, never the dose amounts.
@main
struct PlanProbe {
    struct Plan: Encodable {
        let scenario: String
        let basal: Bool
        let bolus: Bool
    }

    static func main() throws {
        precondition(TimeZone.current.identifier == "Europe/Berlin")
        let rows = try ParityScenarios.allNames.map { name in
            let result = try ParityScenarios.runPipeline(ParityScenarios.build(name))
            guard let calculation = result.determination else {
                throw ParityError("missing determination in \(name)")
            }
            return Plan(
                scenario: name,
                basal: calculation.rate != nil && calculation.duration != nil,
                bolus: (calculation.units ?? 0) > 0
            )
        }
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        FileHandle.standardOutput.write(try encoder.encode(rows))
    }
}
