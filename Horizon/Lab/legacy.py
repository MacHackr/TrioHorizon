"""Run both original SwiftPM suites in an isolated export. Preserve the real test exit codes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from frosty import BASE, BUILD, LAB, ROOT

PACKAGES = ["GlucoseSmoothing", "AlgorithmPackage"]
INPUTS = [*PACKAGES, "Trio/Sources", "TrioTests/OpenAPSSwiftTests"]


def run_tests(work):
    # A local, pinned export keeps ParityHarness diagnostics out of the user's source tree.
    archive = subprocess.check_output(["git", "archive", "--format=tar", BASE, "--", *INPUTS], cwd=ROOT)
    subprocess.run(["tar", "-xf", "-"], cwd=work, input=archive, check=True)
    env = dict(os.environ, TZ="Europe/Berlin", PRINT_STEP_RAMP="1", TRIO_RUN_PERF="1")
    env.pop("TRIO_RECORD_GOLDENS", None)
    env.pop("TEST_RUNNER_TRIO_RECORD_GOLDENS", None)
    linux = []
    if sys.platform.startswith("linux"):
        library = work / "libCoreGraphics.a"
        subprocess.run(["swiftc", "-emit-module", "-emit-library", "-static", "-module-name", "CoreGraphics",
                        LAB / "LinuxFoundation.swift", "-o", library], cwd=work, check=True)
        linux = ["-Xswiftc", "-I" + str(work), "-Xswiftc", "-Xfrontend", "-Xswiftc", "-import-module",
                 "-Xswiftc", "-Xfrontend", "-Xswiftc", "CoreGraphics", "-Xlinker", str(library)]

    codes = {}
    for package in PACKAGES:
        log = BUILD / f"{package}-reference.log"
        cmd = ["swift", "test", "--package-path", package, "-j", "4", "--config-path", work / "config",
               "--security-path", work / "security"]
        with log.open("w") as out:
            run = subprocess.run(cmd + (linux if package == "AlgorithmPackage" else []), cwd=work, env=env,
                                 stdout=out, stderr=subprocess.STDOUT)
        codes[package] = run.returncode
        print(package, "exit", run.returncode, "log", log)
        lines = log.read_text().splitlines()
        for line in [line for line in lines if "Test run with" in line] or lines[-6:]:
            print(line)
    return codes


def inspect(work):
    path = work / "TrioTests/OpenAPSSwiftTests/Parity/goldens"
    failures = {}
    for output in sorted(path.glob("*/actual-*.json")):
        golden = output.with_name(output.name.removeprefix("actual-"))
        old, new = json.loads(golden.read_bytes()), json.loads(output.read_bytes())
        key = str(golden.relative_to(path))
        fields = sorted(k for k in set(old) | set(new) if k not in old or k not in new or old[k] != new[k])
        rate_only = (fields == ["rate", "reason"] and
                     old["reason"].replace(str(old["rate"]), str(new["rate"])) == new["reason"])
        failures[key] = {"fields": fields, "reasonDiffersOnlyByRate": rate_only}
        print(key, fields, "reason differs only by rate:", rate_only)
    return failures


if __name__ == "__main__":
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        output = Path(tmp)
        statuses = run_tests(output)
        differences = inspect(output)
    result = dict(reference=BASE, exits=statuses, mismatches=differences)
    (BUILD / "reference-status.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    sys.exit(1 if any(statuses.values()) else 0)
