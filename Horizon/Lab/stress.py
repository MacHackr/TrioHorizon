"""H3b: exhaustive subsets and pairwise ordering faults on declared Swift paths."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from extract import APP
from frosty import BUILD, LAB

REPORT = LAB.parent / "Results" / "H3b.json"


def evaluate():
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        binary = Path(tmp) / "campaign"
        subprocess.run(["swiftc", "-swift-version", "5", "-strict-concurrency=complete", "-warnings-as-errors",
                        "-parse-as-library", "-DTRIO_HORIZON", "-O", *sorted((APP / "Core").glob("*.swift")),
                        LAB / "FaultCampaign.swift", "-o", binary], check=True)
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
