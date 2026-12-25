#!/usr/bin/env python3
"""Local verification for Trio Horizon. No network, branch changes or fixture updates."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/horizon/verify"
CLOUD_SWIFT = Path("/workspace/.trio/swift-6.2.3/usr/bin")
EXPERIMENTS = [
    ("plans", "frosty"), ("characterization", "test_frosty"), ("H1", "replay"), ("H2", "identity"),
    ("H3a", "alternatives"), ("H3b", "stress"), ("H4", "signals"), ("H5", "connected"),
    ("H6", "interruptions"), ("H7", "pressure"), ("H7-recorded", "timing"), ("H8", "alerts"),
    ("H9-controls", "test_diagnostics"), ("H9", "diagnostics"), ("H10", "omissions"), ("H11", "partial"),
    ("H12", "failure_site"), ("H13", "notifications"),
    ("H14-controls", "test_negative_evidence"), ("H14", "negative_evidence"), ("H15", "terminal"),
    ("H16", "redundancy"), ("H17-controls", "test_indicator"), ("H17", "indicator"),
    ("H18-controls", "test_status_time"), ("H18", "status_time"),
    ("H19-controls", "test_error_time"), ("H19", "error_time"),
]


def environment():
    env = dict(os.environ, TZ="Europe/Berlin", PYTHONDONTWRITEBYTECODE="1")
    if not shutil.which("swiftc") and (CLOUD_SWIFT / "swiftc").exists():
        env["PATH"] = str(CLOUD_SWIFT) + os.pathsep + env["PATH"]
    axe = OUT.parent / "a11y/node_modules/axe-core/axe.min.js"
    if axe.is_file():
        env.setdefault("AXE_PATH", str(axe))
    for key in ("TRIO_RECORD_GOLDENS", "TEST_RUNNER_TRIO_RECORD_GOLDENS"):
        env.pop(key, None)
    return env


def run(label, command, env):
    log = OUT / (label + ".log")
    print(f"{label:<19}", end="", flush=True)
    with log.open("w") as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    lines = log.read_text().strip().splitlines()
    if label == "apple-sdk" and result.returncode == 77:
        print("SKIP    Xcode / iOS simulator SDK unavailable")
        return "skip"
    if result.returncode:
        print(f"FAILED  exit {result.returncode} ({log.relative_to(ROOT)})")
        for line in lines[-12:]:
            print("  " + line[:240])
        return "fail"
    concise = next((s for s in reversed(lines) if "Test run with" in s or "Ran " in s), None)
    if label == "browser" and not env.get("AXE_PATH"):
        print("PARTIAL no axe-core path, automated accessibility checks skipped")
        return "skip"
    print("OK      " + (concise or next(iter(lines), ""))[:100])
    return "pass"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="omit H1–H19, the release plan probe and characterization")
    parser.add_argument("--release", action="store_true", help="run the Horizon Swift tests with -c release")
    parser.add_argument("--web", action="store_true", help="also run browser tests (Playwright, Chromium, optional axe-core)")
    parser.add_argument("--links", action="store_true", help="check internal links and source citations (driver submodules required)")
    parser.add_argument("--reference", action="store_true", help="also run original suites, retaining known failures")
    args = parser.parse_args()
    env = environment()
    OUT.mkdir(parents=True, exist_ok=True)
    if not all(shutil.which(exe, path=env["PATH"]) for exe in ("git", "swift", "swiftc")):
        parser.error("Git and Swift 6.2+ are required. Check PATH.")
    print("Logs:", OUT)
    swift = ["swift", "test", "--package-path", "Horizon", "-j", "4", "-c", "release" if args.release else "debug",
             "--config-path", OUT / "config", "--security-path", OUT / "security",
             "-Xswiftc", "-strict-concurrency=complete", "-Xswiftc", "-warnings-as-errors"]
    steps = [
        ("guard-controls", [sys.executable, "Horizon/Lab/test_guards.py"]),
        ("release-boundary", [sys.executable, "Horizon/Lab/guards.py"]),
        ("swift-core", swift),
        ("apple-sdk", ["bash", "Horizon/Lab/check_ios.sh"]),
    ]
    if not args.quick:
        steps.extend((label, [sys.executable, f"Horizon/Lab/{file}.py"]) for label, file in EXPERIMENTS)
    steps.extend([
        ("study-design", [sys.executable, "Horizon/Study/design.py"]),
        ("viewer-samples", [sys.executable, "Horizon/Simulator/check.py"]),
        ("site-data", [sys.executable, "Horizon/Site/export.py"]),
    ])
    if args.links:
        steps.append(("project-links", [sys.executable, "Horizon/Site/links.py"]))
    if args.web:
        steps.append(("browser", [sys.executable, "Horizon/Site/test_pages.py"]))
    if args.reference:
        steps.append(("original-packages", [sys.executable, "Horizon/Lab/legacy.py"]))
    results = {}
    for label, command in steps:
        results[label] = run(label, command, env)
        if label in ("guard-controls", "release-boundary") and results[label] != "pass":
            print("Stop. Review the release boundary before continuing.")
            break
    print("Passed:", sum(v == "pass" for v in results.values()),
          "Skipped or partial:", [k for k, v in results.items() if v == "skip"],
          "Failed:", [k for k, v in results.items() if v == "fail"])
    return int("fail" in results.values())


if __name__ == "__main__":
    sys.exit(main())
