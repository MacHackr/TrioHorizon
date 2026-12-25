"""H3a: minimal information, recovery, eviction and hidden physical labels."""
import argparse
import json

from frosty import BASE, LAB
from matrix import SHAPES, event, oracle, primary, score, truth, view
from replay import answers, normalized, paired

REPORT = LAB.parent / "Results" / "H3a.json"
HISTORY = 12
STARTS = ["basal-error", "basal-uncertain", "bolus-error", "bolus-uncertain", "ok"]
FAILURES = ("communication", "uncertainDelivery")


def recoveries():
    for index, condition in enumerate(STARTS):
        yield dict(event("both", condition), series=index)
        for step in range(1, HISTORY + 1):
            yield dict(event("idle", name=f"recovery/{condition}/{step}"), series=index)


def twins():
    for case in primary():
        if case["condition"].endswith("-uncertain"):
            for label in (False, True):
                yield dict(case, hiddenOutcome=label)


def simple(case, row, bolus_failed):
    """Explicit decoder for the restricted four-plan experiment, using B and one bit."""
    none = ("notCalled", "notCalled")
    if case["mode"] == "open" or case["condition"] in ("manual", "suspended"):
        return none
    basal = "basal" in SHAPES[case["plan"]]
    bolus = "bolus" in SHAPES[case["plan"]]
    if row["loopStatus"] == "Success":
        return "returned" if basal else none[0], "returned" if bolus else none[1]
    if row.get("error") not in FAILURES:
        return None, None
    if bolus_failed:
        return "returned" if basal else none[0], row["error"]
    return row["error"], none[1]


def ablation(cases, results, traces):
    bits = [r["bolus"] in ("error", "uncertainDelivery") for r in traces]
    logs = [r["basalLog"] for r in results]
    predicted = []
    for case, row, bit, log in zip(cases, results, bits, logs, strict=True):
        if bit != (truth(row)[1] in FAILURES) or log != (truth(row)[0] == "returned"):
            raise ValueError(f"{case['name']}: unexpected extra signal")
        predicted.append(simple(case, row, bit))
    metrics = {"decoderWithOneBit": score(results, predicted)}
    for condition, extended in (("status", False), ("extended", True)):
        for signal, values in (("BolusFailure", bits), ("ExistingBasalLog", logs)):
            metrics[condition + signal] = score(results, oracle(cases, results, extended, values))

    # Train a lookup on perfect availability. Remove a single positive line in turn.
    # This is deliberately brittle and is not an implemented user-facing method.
    perfect = oracle(cases, results, True, logs)
    lookup = {(view(c, r, True), line): pair
              for c, r, line, pair in zip(cases, results, logs, perfect, strict=True)}
    affected = [(c, r) for c, r, line in zip(cases, results, logs, strict=True) if line]
    missing = score([r for _, r in affected],
                    [lookup.get((view(c, r, True), False), (None, None)) for c, r in affected])
    return dict(primary=metrics, omitOneActualLog=missing, existingLogCalls=len(affected))


def prior_outcome(trace, index):
    for record in trace["history"].split(","):
        run, first, second = record.split(":")
        if int(run) == index:
            return first, second
    return None


def recovery(cases, results, traces):
    # The first block enters the journal with run number 1. Later blocks use the same session.
    snapshots = [set() for _ in range(HISTORY)]
    retained = [0] * HISTORY
    controls = 0
    for series, condition in enumerate(STARTS):
        start = series * (HISTORY + 1)
        initial = normalized(truth(results[start]))
        if (condition == "ok") == ("error" in results[start]):
            raise ValueError("unexpected initial state")
        for offset in range(1, HISTORY + 1):
            i = start + offset
            row = results[i]
            trace = traces[i]
            if "error" in row or row["calls"] or "clearError" not in row["effects"]:
                raise ValueError("recovery did not end successfully without a command")
            if len(row["rows"]) != offset + 1 or row["shown"]["key"] != "new":
                raise ValueError("earlier rows did not persist across steps or new row not shown")
            snapshots[offset - 1].add(view(cases[i], row))
            found = prior_outcome(trace, start + 1)
            if offset < HISTORY:
                if found != initial:
                    raise ValueError("earlier answer changed after recovery")
                if condition != "ok":
                    retained[offset - 1] += 1
                else:
                    controls += 1
            elif found is not None or trace["omitted"] != "true":
                raise ValueError("eviction must leave a visible gap")
    if any(len(s) != 1 for s in snapshots):
        raise ValueError("different snapshot after identical continuation")
    return dict(starts=STARTS, followUps=HISTORY, distinctSnapshots=[len(s) for s in snapshots],
                retainedFailures=retained, retainedControlSteps=controls, evictionsWithNotice=len(STARTS))


def indistinguishable(cases, results, traces):
    for first in range(0, len(cases), 2):
        second = first + 1
        if [results[i].get("hiddenOutcome") for i in (first, second)] != [False, True]:
            raise ValueError("hidden worlds were not varied")
        observations = []
        for i in (first, second):
            if "uncertainDelivery" not in answers(traces[i]):
                raise ValueError("the driver reported an uncertain outcome")
            visible = {k: v for k, v in results[i].items() if k != "hiddenOutcome"}
            record = {k: v for k, v in traces[i].items() if k not in ("run", "history", "omitted")}
            observations.append((visible, record))
        if observations[0] != observations[1]:
            raise ValueError("hidden outcome reached the observation")
    return dict(pairs=len(cases) // 2, differentAppObservations=0, uncertainReports=len(cases))


def evaluate():
    groups = [list(recoveries()), primary(), list(twins())]
    cases = [case for group in groups for case in group]
    if [len(g) for g in groups] != [65, 48, 16]:
        raise ValueError("changed design")
    results, traces = paired(cases)
    if any(normalized(truth(r)) != answers(t) for r, t in zip(results, traces, strict=True)):
        raise ValueError("wrong command attribution")
    report = dict(reference=BASE, pairedRuns=len(cases), executionDifferences=0)
    start = 0
    for group, analysis in zip(groups, (recovery, ablation, indistinguishable), strict=True):
        stop = start + len(group)
        report[analysis.__name__] = analysis(group, results[start:stop], traces[start:stop])
        start = stop
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the Horizon report after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if json.loads(REPORT.read_text()) != measured:
        raise SystemExit("H3a differs from the checked-in report")
    print(measured)
