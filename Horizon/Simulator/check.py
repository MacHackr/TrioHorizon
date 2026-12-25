"""Validate the isolated Swift viewer stimuli against the study key and measured H1/H2 endpoints."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
ROOT = PROJECT.parent
CORE = ROOT / "Trio/Sources/Horizon/Core"
BUILD = ROOT / "build/horizon"


def run_probe():
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        binary = Path(tmp) / "Samples"
        subprocess.run(["swiftc", "-DTRIO_HORIZON", "-parse-as-library", "-swift-version", "6",
                        "-strict-concurrency=complete", "-warnings-as-errors", *sorted(CORE.glob("*.swift")),
                        HERE / "Samples.swift", HERE / "SampleProbe.swift", "-o", binary], check=True)
        return json.loads(subprocess.check_output([binary], timeout=30))


def validate(tasks):
    with (PROJECT / "Study/cases.csv").open(newline="") as stream:
        key = list(csv.DictReader(stream))
    h1 = json.loads((PROJECT / "Results/H1.json").read_text())["primary"]["cases"]
    h2 = json.loads((PROJECT / "Results/H2.json").read_text())["h1"]["cases"]
    identities = {case["name"]: case for case in h2}
    if len(key) != 12 or len({t["number"] for t in tasks}) != 12:
        raise ValueError("the twelve tasks must remain distinct")
    for entry, result in zip(key, tasks, strict=True):
        number = int(entry["case"])
        example = h1[number-1]
        status = identities[entry["fixture"]]
        expected = [entry["basal"], entry["bolus"]]
        if (result["number"] != number or entry["fixture"] != example["case"]["name"]
                or expected != result["replies"] or expected != example["truth"] or expected != example["horizon"]
                or result["link"] != example["link"] or result["outcome"] != example["outcome"]
                or result["mark"] != status["creationToMark"] or result["readToWrite"] != status["readToMark"]):
            raise ValueError(f"viewer endpoints changed for task {number}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", type=int, help="print the German text for a task number from cases.csv")
    args = parser.parse_args()
    tasks = run_probe()
    validate(tasks)
    print("Verified 12 viewer tasks against H1/H2 and eight separate synthetic examples. No SwiftUI execution.")
    if args.show is not None:
        chosen = next((t for t in tasks if t["number"] == args.show), None)
        if not chosen:
            parser.error("Choose an H1 task from " + ", ".join(str(t["number"]) for t in tasks))
        print(f"\nH1 · Fall {args.show} · Simulation\n")
        print(*chosen["compact"], sep="\n")
        print("\nZusätzlicher Kontext\n")
        print(*chosen["detail"], sep="\n")


if __name__ == "__main__":
    main()
