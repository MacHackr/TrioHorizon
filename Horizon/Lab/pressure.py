"""H7. Count enqueued view updates under controlled reader delays."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from extract import APP
from frosty import BUILD, LAB, ROOT, git

REPORT = LAB.parent / "Results" / "H7.json"
INITIAL = "fbd44a2c651400c0c4007f1005a78158c82e5acd"
BURSTS = {"single": (1, 0), "loops": (256, 0), "signals": (0, 4096), "mixed": (256, 4096)}
BATCHES = [1, 7, 0]  # 0 = hold everything until the end of the series


def compile_transport(work, old, timing=False):
    name = "Initial" if old else "Coalesced"
    path = APP / "HorizonMonitor.swift"
    text = git("show", f"{INITIAL}:{path.relative_to(ROOT)}") if old else path.read_text()
    if text.count("DispatchQueue.main.async") != (2 if old else 1):
        raise RuntimeError(f"review scheduling sites in {name}")
    file = work / (name + ".swift")
    file.write_text(text.replace("DispatchQueue.main.async", "HeldQueue.main.async"))
    binary = work / name
    flags = ["-DHORIZON_TIMING", LAB / "Timing.swift"] if timing else []
    # Hold the same boundary in both versions, using the same current reducers.
    subprocess.run(["swiftc", "-swift-version", "6", "-parse-as-library", "-warnings-as-errors",
                    "-O", "-DTRIO_HORIZON", *sorted((APP / "Core").glob("*.swift")),
                    file, LAB / "Pressure.swift", *flags, "-o", binary], check=True)
    return binary


def evaluate():
    rows = []
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        programs = [compile_transport(Path(tmp), old) for old in (True, False)]
        for label, (loops, messages) in BURSTS.items():
            size = 11 * loops - loops // 4 + messages
            for batch in BATCHES:
                turns = (size + batch - 1) // batch if batch else 1
                before, after = [json.loads(subprocess.check_output(
                    [exe, str(batch), str(loops), str(messages)], timeout=30
                )) for exe in programs]
                for result in (before, after):
                    if (result["inputs"], result["turns"]) != (size, turns):
                        raise RuntimeError("incomplete handover")
                if before["jobs"] != size or before["peakQueued"] != (batch or size):
                    raise RuntimeError("unexpected prior queue depth")
                if after["jobs"] != turns or after["peakQueued"] != 1:
                    raise RuntimeError("new queue contained additional jobs")
                if batch == 1 and before != after:
                    raise RuntimeError("different immediate publication")
                rows.append(dict(workload=label, loops=loops, messages=messages, batch=batch,
                                 initial=before, coalesced=after))
    return dict(initialMonitor=INITIAL, bursts=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the Horizon report after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if measured != json.loads(REPORT.read_text()):
        raise RuntimeError("H7 differs from the checked-in report")
    for item in measured["bursts"]:
        print(item["workload"], item["batch"], item["initial"]["peakQueued"], item["coalesced"]["peakQueued"])
