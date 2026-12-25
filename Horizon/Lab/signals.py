"""H4: observe unlinked driver uncertainty at the pinned LoopKit and Trio interfaces."""
import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

from extract import APP, MANAGER, between, member
from frosty import BASE, BUILD, LAB, ROOT, git, source
from replay import DEVICE, verify_disabled_source

REPORT = LAB.parent / "Results" / "H4.json"
ERRORS = ["configuration", "connection", "communication", "deviceState", "uncertain"]
FLAGS = ["00", "01", "10", "11"]
LOOPKIT = "15324ca44037c1755e8ab6a0b1579774c0ddf757"


def build(work, release=True, enabled=False):
    def read(rel):
        return source(rel) if release else (ROOT / rel).read_text()

    if git("rev-parse", f"{BASE}:LoopKit").strip() != LOOPKIT:
        raise ValueError("unexpected LoopKit revision")
    if not (ROOT / "LoopKit/.git").exists():
        raise SystemExit("H4 requires the pinned LoopKit submodule. Run git submodule update --init -- LoopKit")
    error_type = git("-C", "LoopKit", "show", f"{LOOPKIT}:LoopKit/DeviceManager/PumpManagerError.swift")
    code = read(DEVICE)
    snippets = {
        "loopkit": error_type,
        "apsError": between(read(MANAGER), "enum APSError: LocalizedError", "// MARK: - Thread-safe loop serialization"),
        "error": member(code, "func pumpManager(_: PumpManager, didError error:"),
        "status": between(code, "func pumpManager(_ pumpManager: PumpManager, didUpdate status:",
                          "        switch status.bolusState {"),
    }
    template = (LAB / "SignalRelay.swift.in").read_text()
    for name, snippet in snippets.items():
        marker = "// LAB:" + name
        if template.count(marker) != 1:
            raise ValueError(f"missing insertion point {marker}")
        template = template.replace(marker, snippet.replace("Date()", "Spy.date"))
    binary = work / ("Frosty" if release else "Horizon" if enabled else "Control")
    program = binary.with_suffix(".swift")
    program.write_text(template)
    flags = ["-DTRIO_HORIZON"] if enabled else []
    files = [] if release else [*sorted((APP / "Core").glob("*.swift")), APP / "HorizonMonitor.swift"]
    # Reflected nested errors include the module name. Keep that input identical across builds.
    subprocess.run(["swiftc", "-module-name", "DriverBoundary", "-swift-version", "5", "-warnings-as-errors", "-parse-as-library",
                    *flags, *files, program, "-o", binary], check=True)
    return binary


def scenarios():
    # 9 x 9 ordered pairs, including repeated messages. Inputs are independent samples.
    for a, b in itertools.product(ERRORS + FLAGS, repeat=2):
        yield 1, [(a, 1600), (b, 1700)]
    yield 0, [("uncertain", 1600), ("01", 1700)]
    yield 2, [("uncertain", 1600), ("01", 1700)]
    yield 2, [("11", 1600), ("uncertain", 1590), ("10", 1700), ("00", 1800)]
    yield 2, [("uncertain", 1600), ("uncertain", 1600), ("uncertain", 1601)]
    yield 0, [("wrapped", 1600), ("communication", 1700)]


def check(programs, runs, steps, counts):
    data = json.dumps(dict(runs=runs, inputs=[dict(label=k, time=t) for k, t in steps]))
    outputs = [json.loads(subprocess.check_output([p], input=data, text=True)) for p in programs]
    sources = {}
    reversed_clock = False
    last = -1
    for (label, time), base, off, on in zip(steps, *outputs, strict=True):
        if base != off or base["effects"] != on["effects"] or not on["recordsUnchanged"]:
            raise ValueError(f"changed effects or changed journal at {steps}")
        channel = None
        if label in FLAGS:
            effects = ["debug"] + (["warning/Pump delivery is uncertain"] if label == "01" else [])
            effects += ["battery", "status/" + ("true" if label.endswith("1") else "false")]
            if base["effects"] != effects:
                raise ValueError(f"unexpected status branch at {steps}")
            if label.endswith("1"):
                channel = "deviceStatus"
        else:
            if not (base["effects"][0] == "warning/Pump error" and base["effects"][1].startswith("sent/")):
                raise ValueError(f"error not forwarded at {steps}")
            if label == "uncertain":
                channel = "driverError"
            if on["classifier"] != [label == "uncertain"] * 2:
                raise ValueError(f"wrong typed response classification at {steps}")
            counts["errorClassifications"] += 2
        if channel:
            counts[channel] += 1
            reversed_clock |= time < last
            last = time
            sources.pop(channel, None)
            sources[channel] = time
        expected = [f"{k}/{v}" for k, v in reversed(sources.items())]
        if on["signals"] != expected or on["reversed"] != reversed_clock:
            raise ValueError(f"wrong independent signals {on} for {steps}")
        counts["inputs"] += 1
    counts["sequences"] += 1


def evaluate():
    verify_disabled_source(DEVICE)
    BUILD.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        programs = [build(work), build(work, False), build(work, False, True)]
        for runs, steps in scenarios():
            check(programs, runs, steps, counts)
    return dict(reference=BASE, loopkit=LOOPKIT, comparison=dict(counts), primaryPairs=81,
                alteredRunRecords=0, changedObservedEffects=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the Horizon report after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if json.loads(REPORT.read_text()) != measured:
        raise SystemExit("H4 differs from the checked-in report")
    print(measured)
