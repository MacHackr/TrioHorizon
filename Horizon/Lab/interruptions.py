"""H6. Compare the same Swift paths before, during and after a delayed callback."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from extract import MANAGER, OPEN_APS, run_cases
from frosty import BASE, BUILD, LAB
from matrix import KINDS, primary, truth
from replay import DEVICE, STATUS_VIEW, answers, check_io, normalized, verify_disabled_source

REPORT = LAB.parent / "Results" / "H6.json"


def same_information(point):
    """The measured in-flight fields. Exclude the gate label and the driver's own entry list."""
    return {k: v for k, v in point.items() if k not in ("phase", "entered", "observation")}


def check_stops(index, case, row, active, totals):
    stops = row["stops"]
    called = [c["kind"] for c in row["calls"]]
    if [p["phase"] for p in stops] != ["read", *called]:
        raise RuntimeError(f"{case['name']}: mismatch between stops and driver entries")
    if len(called) > 1 and called != list(KINDS):
        raise RuntimeError("unexpected driver order")
    cancelled = False
    for i, (stop, measured) in enumerate(zip(stops, active, strict=True)):
        if stop["phase"] == case.get("cancelAt"):
            cancelled = True
        if stop["cancelled"] != cancelled or stop["entered"] != called[:i] or not stop["loopRunning"]:
            raise RuntimeError(f"{case['name']}: driver or task state inconsistent")
        if stop["basalLog"] != (i == 2):
            raise RuntimeError(f"{case['name']}: unexpected log state")
        expected = dict(run=str(index), outcome="inProgress", link="same", mark="pending",
                        basal="unknown", bolus="unknown")
        if i:
            expected[called[i - 1]] = "pending"
        if i == 2:
            expected["basal"] = "returned"
        if measured != expected:
            raise RuntimeError(f"{case['name']}: at {stop['phase']} saw {measured} instead of {expected}")
        totals["afterRead" if i == 0 else "beforeCallback"] += 1
        if cancelled:
            totals["pendingWithCancellation"] += 1
        if i == 1 and not case.get("cancelAt"):
            if same_information(stops[0]) != same_information(stop):
                raise RuntimeError(f"{case['name']}: measured fields differentiated the first entry")
            totals["equalBeforeAndDuringFirstCall"] += 1
    if row["cancelledAtExit"] != cancelled or cancelled != ("cancelAt" in case):
        raise RuntimeError(f"{case['name']}: missed cancellation")
    if cancelled:
        totals["cancelledAt" + case["cancelAt"].title()] += 1
        if called.index(case["cancelAt"]) + 1 < len(called):
            totals["anotherCallAfterCancellation"] += 1


def evaluate():
    for path in (MANAGER, OPEN_APS, STATUS_VIEW, DEVICE):
        verify_disabled_source(path)
    inputs = [c for c in primary() if c["mode"] == "closed" and c["condition"] not in ("suspended", "manual")]
    if len(inputs) != 24:
        raise RuntimeError("unexpected matrix")
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        # Discover reachable cancellation points from the immediate reference, not the observer.
        direct = run_cases(work, inputs)
        reference = {c["name"]: r for c, r in zip(inputs, direct, strict=True)}
        cases = inputs + [dict(c, cancelAt=call["kind"]) for c in inputs for call in reference[c["name"]]["calls"]]
        base = run_cases(work, cases, deferred=True)
        control = run_cases(work, cases, release=False, deferred=True)
        observed = run_cases(work, cases, release=False, enabled=True, deferred=True)

    totals = Counter()
    details = []
    for index, (case, row, off, on) in enumerate(zip(cases, base, control, observed, strict=True), 1):
        progress = [p.pop("observation") for p in on["stops"]]
        for build in (row, off):
            for point in build["stops"]:
                if point.pop("observation"):
                    raise RuntimeError("monitor running in control")
        final = check_io(case, row, off, on, index)
        check_stops(index, case, row, progress, totals)
        direct_row = reference[case["name"]]
        if {k: v for k, v in row.items() if k not in ("stops", "cancelledAtExit")} != direct_row:
            raise RuntimeError(f"{case['name']}: timing or cancellation changed the released path")
        if answers(final) != normalized(truth(row)):
            raise RuntimeError(f"{case['name']}: final answers differ from driver")
        details.append(dict(case=case["name"], cancelAt=case.get("cancelAt"),
                            calls=[c["kind"] for c in row["calls"]], final=list(answers(final)),
                            beforeReply=[[p[k] for k in KINDS] for p in progress[1:]]))
    return dict(reference=BASE, immediateControls=len(inputs), pairedRuns=len(cases), counts=dict(totals),
                executionDifferences=0, changedAfterDelayOrCancellation=0, cases=details)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the Horizon report after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    elif measured != json.loads(REPORT.read_text()):
        raise RuntimeError(f"review differences from {REPORT.name}")
    print("H6:", measured["pairedRuns"], "paired runs.", measured["counts"])
