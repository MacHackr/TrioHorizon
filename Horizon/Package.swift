// swift-tools-version: 5.9
import PackageDescription

// The app compiles the very same files under Trio/Sources/Horizon/Core.
let package = Package(
    name: "TrioHorizonResearch",
    platforms: [.macOS(.v14), .iOS(.v17)],
    targets: [
        .target(name: "HorizonCore", swiftSettings: [.define("TRIO_HORIZON")]),
        .testTarget(name: "HorizonCoreTests", dependencies: ["HorizonCore"])
    ]
)
