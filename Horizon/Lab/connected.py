"""H5: join the fixed Swift scenario pipeline to validation, storage and the driver boundary."""
import argparse
from collections import Counter
import json

from frosty import BASE, LAB, PLANS
from matrix import KINDS, SHAPES, event, oracle, score, truth
from replay import answers, normalized, paired, score_pair

REPORT = LAB.parent / "Results" / "H5.json"


def cases():
    plans = json.loads(PLANS.read_text())
    if plans["source"] != BASE:
        raise ValueError("unexpected plan source")
    for plan in plans["plans"]:
        scenario = plan["scenario"]
        shape = next(k for k, types in SHAPES.items() if all((t in types) == plan[t] for t in KINDS))
        yield event(scenario), shape
        yield event(scenario, prior=True), shape
        for kind in KINDS:
            if plan[kind]:
                for suffix in ("error", "uncertain"):
                    yield event(scenario, kind + "-" + suffix), shape


def score_selected(tests, results, recordings):
    # As in H1, the oracle receives the plan shape, never the scenario label.
    return dict(status=score(results, oracle(tests, results)),
                extended=score(results, oracle(tests, results, True)),
                extendedWithLog=score(results, oracle(tests, results, True, [r["basalLog"] for r in results])),
                horizon=score_pair(results, [answers(r) for r in recordings]))


def evaluate():
    inputs, shapes = zip(*cases(), strict=True)
    if len(inputs) != 70:
        raise ValueError("unexpected coverage")
    base, traces = paired(inputs, integrated=True)
    rows = []
    without_prior = []
    for case, shape, original, trace in zip(inputs, shapes, base, traces, strict=True):
        scenario = case["plan"]
        stale = scenario == "stale-bg-error"
        actual = normalized(truth(original))
        if actual != answers(trace) or original["effects"].count("pipeline") != 1:
            raise ValueError(f"{case['name']}: pipeline not executed or inaccurate receipt")
        if stale:
            if original["calls"] or original["sawCreation"] or trace["outcome"] != "calculationFailed":
                raise ValueError("unexpected stale case")
            if case["prior"] and (trace["mark"] != "noCreation" or original.get("reported") != "old"
                                  or original["rows"][0]["enacted"] or original.get("shown")):
                raise ValueError("unexpected previous-row outcome on stale input")
        else:
            expected_order = list(SHAPES[shape])
            if case["condition"].startswith("basal-"):
                expected_order = ["basal"]
            if [c["kind"] for c in original["calls"]] != expected_order:
                raise ValueError(f"{case['name']}: calls differ from source plan")
            if trace["link"] != "same" or trace["mark"] != "same" or trace["readToWrite"] != "same":
                raise ValueError(f"{case['name']}: expected successful row matching")
            expected = {"ok": "returned", "error": "error", "uncertain": "uncertainDelivery"}
            if actual[KINDS.index(expected_order[-1])] != expected[case["condition"].split("-")[-1]]:
                raise ValueError(f"{case['name']}: missed injection")
        rows.append(dict(scenario=scenario, prior=case["prior"], input=case["condition"], shape=shape,
                         replies=actual, outcome=trace["outcome"], created=original["sawCreation"],
                         reported=original.get("reported"), visible=(original.get("shown") or {}).get("key"),
                         mark=trace["mark"], ring=original["ring"]))
        if not case["prior"]:
            without_prior.append((dict(case, plan=shape), original, trace))
    # Do not let the 14 additional normal runs with prior data change the fault comparison.
    metrics = score_selected(*zip(*without_prior, strict=True))
    return dict(reference=BASE, pairedRuns=len(base), executionDifferences=0,
                argumentChecks=sum(len(r["calls"]) for r in base),
                outcomes=Counter(r["outcome"] for r in traces), noPriorScores=metrics, cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the Horizon report after review")
    args = parser.parse_args()
    measured = json.loads(json.dumps(evaluate()))
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if json.loads(REPORT.read_text()) != measured:
        raise SystemExit("H5 differs from the checked-in report")
    print({k: v for k, v in measured.items() if k != "cases"})
