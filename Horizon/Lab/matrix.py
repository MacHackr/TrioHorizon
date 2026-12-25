"""H1 design and ability to distinguish outcomes, evaluated independently of the observer."""
from collections import defaultdict
import json

from frosty import PLANS

KINDS = ("basal", "bolus")
SHAPES = {"idle": (), "basal": ("basal",), "bolus": ("bolus",), "both": KINDS}


def event(plan, condition="ok", prior=False, mode="closed", elapsed=60, name=None):
    key = f"{mode}/{plan}/{condition}/{'prior' if prior else 'first'}/{elapsed}"
    return dict(name=name or key, mode=mode, plan=plan, prior=prior, condition=condition, elapsed=elapsed)


def primary():
    cases = []
    for prior in (False, True):
        for plan, kinds in SHAPES.items():
            for condition in ("ok", "suspended", "manual"):
                cases.append(event(plan, condition, prior))
            cases.append(event(plan, prior=prior, mode="open"))
            for kind in kinds:
                for fault in ("error", "uncertain"):
                    cases.append(event(plan, f"{kind}-{fault}", prior))
    if len(cases) != 48 or len({c["name"] for c in cases}) != 48:
        raise ValueError("primary matrix changed")
    return cases


def fixture_cases():
    # Held apart from the structural matrix. A stale input is not a successful no-op.
    for plan in json.loads(PLANS.read_text())["plans"]:
        shape = next(key for key, kinds in SHAPES.items() if all((k in kinds) == plan[k] for k in KINDS))
        condition = "invalid-cgm" if plan["scenario"] == "stale-bg-error" else "ok"
        yield event(shape, condition, name=plan["scenario"])


def challenges():
    for condition in ("no-row", "fetch-fails", "read-fails", "save-fails", "foreign-row", "late-row",
                      "pump-gone", "missing-id", "calculation-fails", "invalid-cgm"):
        for prior in (False, True):
            yield event("both", condition, prior)
    for plan in ("zero", "no-duration", "negative"):
        yield event(plan)
    for mode in ("basalTesting", "lowGlucoseSuspend"):
        for plan in ("zero", "basal", "idle"):
            yield event(plan, mode=mode)
    for age in (-1, 299, 300, 301, 330, 331, 630, 631, 1801, 86401):
        yield event("basal", elapsed=age)
    yield event("idle", "device-issue", mode="open")


def truth(row):
    """Read the pump's own journal. No predicted plan, failure name or Horizon value enters here."""
    calls = row["calls"]
    if len({c["kind"] for c in calls}) != len(calls):
        raise ValueError("unexpected duplicate command")
    states = {c["kind"]: c["result"] for c in calls}
    if set(states) - set(KINDS):
        raise ValueError("unrecognized command")
    return tuple(states.get(k, "notCalled") for k in KINDS)


def view(case, row, extended=False):
    """Oracle A gets more precision than rendered text. B gets additional internal facts."""
    key = {
        "mode": case["mode"],
        "manual": case["condition"] == "manual",
        "deviceIssue": case["condition"] == "device-issue",
        "loopAge": row.get("loopAge"),
        "shown": row.get("shown"),
        "ring": row["ring"],
        "error": row.get("error"),
    }
    if extended:
        key.update(
            suspended=case["condition"] == "suspended",
            plan=case["plan"],
            rows=row["rows"],
            status=row["loopStatus"],
        )
    return json.dumps(key, sort_keys=True)


def oracle(cases, results, extended=False, signals=None):
    possible = defaultdict(lambda: [set(), set()])
    keys = []
    if signals is None:
        signals = [None] * len(cases)
    for case, row, signal in zip(cases, results, signals, strict=True):
        key = view(case, row, extended), signal
        keys.append(key)
        for column, state in zip(possible[key], truth(row), strict=True):
            column.add(state)
    return [tuple(next(iter(v)) if len(v) == 1 else None for v in possible[key]) for key in keys]


def score(results, answers):
    correct = wrong = unknown = complete = 0
    for row, pair in zip(results, answers, strict=True):
        actual = truth(row)
        complete += tuple(pair) == actual
        for expected, response in zip(actual, pair, strict=True):
            if response is None:
                unknown += 1
            elif response == expected:
                correct += 1
            else:
                wrong += 1
    return dict(complete=complete, correct=correct, unknown=unknown, wrong=wrong,
                runs=len(results), questions=len(results) * len(KINDS))
