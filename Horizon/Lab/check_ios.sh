#!/usr/bin/env bash
# Type-check the presentation layer without signing or loading the therapy app.
set -euo pipefail
cd "$(dirname "$0")/../.."
if ! command -v xcrun >/dev/null 2>&1 || ! xcrun --sdk iphonesimulator --show-sdk-path >/dev/null 2>&1; then
    echo "Skipped: Xcode and the iOS Simulator SDK are required." >&2
    exit 77
fi
sdk="$(xcrun --sdk iphonesimulator --show-sdk-path)"
xcrun --sdk iphonesimulator swiftc -target "$(uname -m)-apple-ios17.6-simulator" -sdk "$sdk" \
    -parse-as-library -typecheck -swift-version 5 -DTRIO_HORIZON \
    Trio/Sources/Horizon/Core/*.swift Trio/Sources/Horizon/HorizonLoopPanel.swift
bash Horizon/Simulator/build.sh --check
