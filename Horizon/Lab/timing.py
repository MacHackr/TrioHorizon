"""Descriptive H7 timing experiment. Recorded totals and fresh runs are deliberately separate."""
import argparse
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import tempfile

from frosty import BUILD, LAB
from pressure import INITIAL, compile_transport

REPORT = LAB.parent / "Results" / "H7Timing.json"
BLOCKS, LOOPS = 20, 512
BATCHES = [1, 128]


def measure():
    rows = []
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        programs = {key: compile_transport(Path(tmp), key == "initial", timing=True)
                    for key in ("initial", "coalesced")}
        for batch in BATCHES:
            for index in range(BLOCKS):
                order = list(programs) if index % 2 == 0 else list(reversed(programs))
                row = {"batch": batch, "first": order[0]}
                for key in order:
                    row[key] = json.loads(subprocess.check_output(
                        [programs[key], str(LOOPS), str(batch)], timeout=15
                    ))
                rows.append(row)
    return dict(initialMonitor=INITIAL, system=platform.system(), machine=platform.machine(),
                compiler=subprocess.check_output(["swiftc", "--version"], text=True).splitlines()[0],
                loops=LOOPS, blocks=rows, fields=["submitNS", "throughDeliveryNS", "jobs"])


def summarize(report):
    if report["initialMonitor"] != INITIAL or report["loops"] != LOOPS:
        raise RuntimeError("unexpected timing reference")
    if len(report["blocks"]) != len(BATCHES) * BLOCKS:
        raise RuntimeError("incomplete sample")
    print(report["system"], report["machine"], report["compiler"])
    print("Block mean microseconds per loop. Columns: median [min, max], paired median difference.")
    for batch in BATCHES:
        rows = [r for r in report["blocks"] if r["batch"] == batch]
        if len(rows) != BLOCKS:
            raise RuntimeError("incomplete batch")
        for i, row in enumerate(rows):
            if row["first"] != ("initial" if i % 2 == 0 else "coalesced"):
                raise RuntimeError("unbalanced order")
            for key, jobs in (("initial", LOOPS * 11), ("coalesced", LOOPS // batch)):
                start, end, count = row[key]
                if not 0 < start <= end or count != jobs:
                    raise RuntimeError(f"inconsistent measurement for {key}")
        for i, metric in enumerate(("producer", "including reader")):
            old, new = [[r[key][i] / LOOPS / 1000 for r in rows] for key in ("initial", "coalesced")]
            print(batch, metric, *[f"{median(x):.3f} [{min(x):.3f}, {max(x):.3f}]" for x in (old, new)],
                  f"{median(b - a for a, b in zip(old, new, strict=True)):+.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true", help="time a new run under build/horizon")
    args = parser.parse_args()
    if args.measure:
        report = measure()
        summarize(report)
        output = BUILD / "timing-latest.json"
        output.write_text(json.dumps(report, indent=2) + "\n")
        print("Saved", output)
    else:
        summarize(json.loads(REPORT.read_text()))
