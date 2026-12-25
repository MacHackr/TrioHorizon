"""Run the released Swift algorithm fixtures. Requires the pinned Git object and Swift 6.2+."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = "3491b2b12894cabc5701f9b036be00e25c685485"
LAB = Path(__file__).resolve().parent
ROOT = LAB.parent.parent
BUILD = ROOT / "build" / "horizon"
PLANS = LAB / "plans.json"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def source(path):
    return git("show", f"{BASE}:{path}")


def build_algorithm(work):
    """Compile the selected source blobs, never switching or rewriting the checkout."""
    def run(*cmd):
        return subprocess.check_output(cmd, cwd=work, text=True, env={**os.environ, "TZ": "Europe/Berlin"})

    def export(path):
        dest = work / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(source(path))
        return dest

    export("AlgorithmPackage/Package.swift")
    package = json.loads(run("swift", "package", "--package-path", "AlgorithmPackage", "dump-package"))
    target = next(t for t in package["targets"] if t["name"] == "Trio")
    paths = ["Trio/Sources/" + entry for entry in target["sources"]]
    inputs = git("ls-tree", "-r", "--name-only", BASE, "--", *paths).splitlines()
    swift_files = [export(path) for path in sorted(set(inputs)) if path.endswith(".swift")]
    if not swift_files:
        raise RuntimeError("empty baseline source list")

    flags = ["-parse-as-library", "-swift-version", "5", "-I", work]
    if sys.platform.startswith("linux"):
        run("swiftc", "-emit-module", "-emit-library", "-static", "-module-name", "CoreGraphics",
            LAB / "LinuxFoundation.swift", "-o", "libCoreGraphics.a")
        flags += ["-Xfrontend", "-import-module", "-Xfrontend", "CoreGraphics"]
    run("swiftc", *flags, "-whole-module-optimization", "-DTRIO_ALGORITHM_PACKAGE",
        "-enable-testing", "-emit-module", "-emit-library", "-static", "-module-name", "Trio",
        *swift_files, "-o", "libTrio.a")

    tests = "TrioTests/OpenAPSSwiftTests/"
    fixtures = [export(tests + path + ".swift") for path in (
        "Parity/ParityInputs", "Parity/ParityScenarios", "Parity/ParityHarness", "utils/Extensions", "PumpRateTables"
    )]
    libs = ["libTrio.a"]
    if sys.platform.startswith("linux"):
        libs.append("libCoreGraphics.a")
    return flags, fixtures, [work / lib for lib in libs]


def run_probe(work):
    flags, fixtures, libs = build_algorithm(work)
    subprocess.run(["swiftc", *flags, *fixtures, LAB / "PlanProbe.swift", *libs, "-o", "plans"], cwd=work, check=True)
    plans = json.loads(subprocess.check_output(["./plans"], cwd=work, env={**os.environ, "TZ": "Europe/Berlin"}))
    if len(plans) != 14 or len({p["scenario"] for p in plans}) != 14:
        raise RuntimeError("expected 14 distinct release scenarios")
    tests = "TrioTests/OpenAPSSwiftTests/"
    for row in plans:
        ref = json.loads(source(tests + "Parity/goldens/" + row["scenario"] + "/determination.json"))
        shape = ref.get("rate") is not None and ref.get("duration") is not None, (ref.get("units") or 0) > 0
        if (row["basal"], row["bolus"]) != shape:
            raise RuntimeError("plan flags disagree with the release fixture for " + row["scenario"])
    return {"source": BASE, "plans": plans}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh only the Horizon plan fixture")
    args = parser.parse_args()
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        result = run_probe(Path(tmp))
    if args.write:
        PLANS.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    if result != json.loads(PLANS.read_text()):
        sys.exit("Plan shape differs from Horizon/Lab/plans.json")
    print(f"Matched {len(result['plans'])} Swift scenario plans from {BASE}")
