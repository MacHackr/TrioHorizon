"""H3b: exhaustive subsets and pairwise ordering faults on declared Swift paths."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from extract import APP
from frosty import BUILD, LAB, ROOT, git
from omissions import previous_files

REPORT = LAB.parent / "Results" / "H3b.json"
BEFORE = "dec69115a2184d318ce3b453c4d5ee629f4c6888"


def evaluate(*, historical=True):
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        binary = Path(tmp) / "campaign"
        script = LAB / "FaultCampaign.swift"
        sources = sorted((APP / "Core").glob("*.swift"))
        if historical:
            sources = [p for p in previous_files(Path(tmp), BEFORE) if p.name != "HorizonMonitor.swift"]
            snapshot = Path(tmp) / script.name
            snapshot.write_text(git("show", f"{BEFORE}:{script.relative_to(ROOT)}"))
            script = snapshot
        subprocess.run(["swiftc", "-swift-version", "5", "-strict-concurrency=complete", "-warnings-as-errors",
                        "-parse-as-library", "-DTRIO_HORIZON", "-O", *sources, script, "-o", binary], check=True)
        return json.loads(subprocess.check_output([binary]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the Horizon report after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if json.loads(REPORT.read_text()) != measured:
        raise SystemExit("H3b differs from the checked-in report")
    print(measured)
