"""Validate the isolated Swift viewer stimuli against the study key and measured H1/H2 endpoints."""
import argparse
import csv
import json
from pathlib import Path
import plistlib
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
ROOT = PROJECT.parent
CORE = ROOT / "Trio/Sources/Horizon/Core"
BUILD = ROOT / "build/horizon"


def viewer_boundary():
    """Inspect the actual build file list. This does not type-check SwiftUI."""
    script = HERE / "build.sh"
    subprocess.run(["bash", "-n", script], check=True)
    paths = [ROOT / s for s in subprocess.check_output(["bash", script, "--sources"], text=True).splitlines()]
    model = [CORE / f"Horizon{name}.swift" for name in ("Record", "Journal", "Signals", "Overview", "Text")]
    expected = [*model, CORE.parent / "HorizonLoopPanel.swift", HERE / "Samples.swift", HERE / "Viewer.swift"]
    if paths != expected or any(file.is_symlink() for file in paths):
        raise ValueError("review the standalone viewer build inputs")
    for path in paths:
        imports = set(re.findall(r"^\s*import\s+(\w+)", path.read_text(), flags=re.MULTILINE))
        if not imports <= {"Foundation", "SwiftUI"}:
            raise ValueError(f"{path}: review non-presentation import")
    info = plistlib.loads((HERE / "Info.plist").read_bytes())
    if (info["CFBundleSupportedPlatforms"] != ["iPhoneSimulator"] or info["CFBundleExecutable"] != "HorizonViewer"
            or info["CFBundleIdentifier"] != "org.triohorizon.research.viewer"
            or "UIBackgroundModes" in info or "CFBundleURLTypes" in info):
        raise ValueError("review bundle and simulator scope")
    targets = ("arm64-apple-ios17.6", "arm64-apple-ios17.6-simulator", "x86_64-apple-ios17.6-simulator")
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        guard = Path(tmp) / "Guard.swift"
        guard.write_text((HERE / "Viewer.swift").read_text().split("import SwiftUI", 1)[0])
        for target in targets:
            frontend = ["swiftc", "-frontend", "-target", target]
            for enabled in (False, True):
                flags = ["-DTRIO_HORIZON"] if enabled else []
                proc = subprocess.run([*frontend, "-typecheck", "-parse-stdlib", *flags, guard],
                                      text=True, capture_output=True)
                if enabled and target.endswith("-simulator"):
                    if proc.returncode:
                        raise ValueError(proc.stderr)
                    subprocess.run([*frontend, "-parse", *flags, *paths], check=True)
                elif proc.returncode != 1 or "error: The Horizon viewer requires an iOS simulator" not in proc.stderr:
                    raise ValueError("expected the viewer guard to reject this configuration")
    return model


def run_probe(model):
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        binary = Path(tmp) / "Samples"
        subprocess.run(["swiftc", "-DTRIO_HORIZON", "-parse-as-library", "-swift-version", "6",
                        "-strict-concurrency=complete", "-warnings-as-errors", *model,
                        HERE / "Samples.swift", HERE / "SampleProbe.swift", "-o", binary], check=True)
        return json.loads(subprocess.check_output([binary], timeout=30))


def validate(tasks):
    with (PROJECT / "Study/cases.csv").open(newline="") as stream:
        key = list(csv.DictReader(stream))
    h1 = json.loads((PROJECT / "Results/H1.json").read_text())["primary"]["cases"]
    h2 = json.loads((PROJECT / "Results/H2.json").read_text())["h1"]["cases"]
    identities = {case["name"]: case for case in h2}
    examples = {t["number"]: t for t in tasks}
    if len(key) != 24 or len(examples) != 12 or {int(row["viewer"]) for row in key} != examples.keys():
        raise ValueError("the twelve paired tasks must remain distinct")
    checked = {}
    for entry in key:
        number = int(entry["case"])
        viewer = int(entry["viewer"])
        result = examples[viewer]
        example = h1[number-1]
        status = identities[entry["fixture"]]
        expected = [entry["basal"], entry["bolus"]]
        if (number in checked or (number - 1) % 24 != (viewer - 1) % 24
                or int(entry["prior"]) != example["case"]["prior"] or entry["fixture"] != example["case"]["name"]
                or expected != result["replies"] or expected != example["truth"] or expected != example["horizon"]
                or result["link"] != example["link"] or result["outcome"] != example["outcome"]
                or result["mark"] != status["creationToMark"] or result["readToWrite"] != status["readToMark"]):
            raise ValueError(f"viewer endpoints changed for task {number}")
        checked[number] = result
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", type=int, help="print the German text for a task number from cases.csv")
    args = parser.parse_args()
    BUILD.mkdir(parents=True, exist_ok=True)
    tasks = run_probe(viewer_boundary())
    checked = validate(tasks)
    print("Verified 12 viewer tasks against 24 H1/H2 cases and eight separate synthetic examples. No SwiftUI execution.")
    print("Inspected bundle manifest, eight source paths, Swift syntax and six isolated simulator guard cases.")
    if args.show is not None:
        chosen = checked.get(args.show)
        if not chosen:
            parser.error("Choose an H1 task from " + ", ".join(map(str, sorted(checked))))
        print(f"\nH1 · Fall {args.show} · Simulation\n")
        print(*chosen["compact"], sep="\n")
        print("\nZusätzlicher Kontext\n")
        print(*chosen["detail"], sep="\n")


if __name__ == "__main__":
    main()
