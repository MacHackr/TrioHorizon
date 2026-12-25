#!/usr/bin/env bash
# Build the isolated inspection viewer. No app project, package resolution, installation or deployment.
set -euo pipefail
cd "$(dirname "$0")/../.."
panel="Trio/Sources/Horizon"
sources=(
    "$panel/Core/HorizonRecord.swift"
    "$panel/Core/HorizonJournal.swift"
    "$panel/Core/HorizonSignals.swift"
    "$panel/Core/HorizonOverview.swift"
    "$panel/Core/HorizonText.swift"
    "$panel/HorizonLoopPanel.swift"
    Horizon/Simulator/Samples.swift
    Horizon/Simulator/Viewer.swift
)
case "${1:-}" in
    --sources) printf '%s\n' "${sources[@]}"; exit 0 ;;
    --check|"") ;;
    *) echo "Usage: $0 [--check | --sources]" >&2; exit 64 ;;
esac
if ! command -v xcrun >/dev/null 2>&1 || ! sdk="$(xcrun --sdk iphonesimulator --show-sdk-path)"; then
    echo "Skipped: Xcode and the iOS Simulator SDK are required." >&2
    exit 77
fi
compiler=(xcrun --sdk iphonesimulator swiftc -sdk "$sdk" -target "$(uname -m)-apple-ios17.6-simulator"
          -parse-as-library -swift-version 5 -DTRIO_HORIZON -module-name HorizonViewer)
if [[ "${1:-}" == "--check" ]]; then
    "${compiler[@]}" -typecheck "${sources[@]}"
    exit 0
fi
mkdir -p build/horizon
folder="$(mktemp -d "$PWD/build/horizon/viewer.XXXXXX")"
bundle="$folder/HorizonViewer.app"
mkdir "$bundle"
cp Horizon/Simulator/Info.plist "$bundle/Info.plist"
plutil -lint "$bundle/Info.plist" >&2
"${compiler[@]}" "${sources[@]}" -o "$bundle/HorizonViewer"
# Ad-hoc local signature. No account, provisioning profile or signing identity.
codesign --force --sign - --timestamp=none "$bundle" >&2
codesign --verify --strict "$bundle" >&2
printf '%s\n' "$bundle"
