"""H11. Compare two loss-tolerant rules with complete sets of compatible executions."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import subprocess
import tempfile

import connected
import omissions
from extract import run_cases
from frosty import BASE, BUILD, LAB, build_algorithm
from matrix import primary, truth
from replay import answers, normalized, score_pair, split

SWIFT = LAB / "PartialEvidence.swift"
OBSERVER = "4e437bb8e8ae32f79e571920247b124130a9bc9b"
REPORT = LAB.parent / "Results/H11.json"
NONE, OK = "notCalled", "returned"
FAILURES = {"error": "E", "uncertainDelivery": "U"}


def subsets(items):
    for size in range(len(items) + 1):
        yield from combinations(items, size)


def origins():
    """Enumerate possible pairs by control flow, without using any laboratory cases."""
    for first in (NONE, OK):
        for second in (NONE, OK):
            yield "S", (first, second), False
            for terminal in FAILURES.values():
                yield terminal, (first, second), True  # additional non-call failure
        for failure, terminal in FAILURES.items():
            yield terminal, (first, failure), False
    for failure, terminal in FAILURES.items():
        yield terminal, (failure, NONE), False


def places(pair):
    first, second = pair
    symbols = []
    for kind, value, start, end in (("basal", first, "b", "B"), ("bolus", second, "o", "O")):
        if value != NONE:
            symbols.append((kind + ".calling", start))
        if value == OK:
            symbols.append((kind + ".returned", end))
    if first != NONE:
        symbols.append(("basal.branch", "x"))
    if second != NONE:
        symbols.append(("bolus.branch", "y"))
    return dict(symbols)


def word(sites, terminal, omit):
    return "+" + "".join(token for key, token in sites.items() if key not in omit) + terminal


def unique(pairs):
    return [column[0] if len(set(column)) == 1 else None for column in zip(*pairs, strict=True)]


def run_rules(work):
    possible = {"E": defaultdict(set), "W": defaultdict(set)}
    alternatives = []
    for terminal, pair, extra in origins():
        sites = places(pair)
        for omit in subsets(sites):
            observed = word(sites, terminal, omit)
            possible["W"][observed].add(pair)
            if extra:
                alternatives.append((observed, pair, bool(omit)))
            else:
                possible["E"][observed].add(pair)
    # All 64 subsets of a successful two-step path are possible. For an
    # error, E forbids the last return, W permits every subset again.
    counts = {name: len(cases) for name, cases in possible.items()}
    if counts != {"E": 64 + 2 * 32, "W": 3 * 64}:
        raise ValueError("coverage of the symbol space changed")
    binary = work / "Partial"
    subprocess.run(["swiftc", "-swift-version", "6", "-parse-as-library", "-strict-concurrency=complete",
                    "-warnings-as-errors", SWIFT, "-o", binary], check=True)
    invalid = ["", "U", "+", "+Eo", "+bbU", "+zE", "+BOoU", "+BOyxyS"]
    outputs = json.loads(subprocess.check_output([binary], text=True,
                         input=json.dumps(sorted(possible["W"]) + invalid)))
    if outputs.keys() != possible["W"].keys():
        raise ValueError("unexpected set of supported evidence strings")
    table = []
    for observed in sorted(outputs):
        expected = {"direct": [OK if site in observed else None for site in "BO"]}
        row = dict(observed=observed)
        for policy, cases in possible.items():
            if observed in cases:
                expected[policy] = unique(cases[observed])
                row[policy] = sorted(map(list, cases[observed]))
        if outputs[observed] != expected:
            raise ValueError((observed, outputs[observed], expected))
        table.append(row)

    # These are hypothetical non-call failures, outside E's assumption.
    negative = {}
    for lost in (False, True):
        for policy in ("E", "W"):
            rejected = wrong = uncertain = runs = 0
            for observed, actual, missing in alternatives:
                if missing != lost:
                    continue
                runs += 1
                if policy not in outputs[observed]:
                    rejected += 1
                    continue
                reply = outputs[observed][policy]
                errors = [r for r, t in zip(reply, actual, strict=True) if r is not None and r != t]
                wrong += bool(errors)
                uncertain += "uncertainDelivery" in errors
            if policy == "W" and (wrong or rejected):
                raise ValueError("W unsupported on its own expanded domain")
            group = "omissions" if lost else "complete"
            negative.setdefault(group, {})[policy] = dict(runs=runs, incompatible=rejected, wrongRuns=wrong,
                                                        wrongUncertainty=uncertain)
    return outputs, dict(wordCounts=counts,
                         words=table, nonCallFailures=negative)


def capture(work, integrated):
    """Tap only delivered observations, in a temporary instrumented copy of Horizon."""
    code, files = omissions.with_branches(work, integrated, revision=OBSERVER)
    code = omissions.replace_once(code, '"run": String(record.id),',
                                  '"run": String(record.id), "evidence": PartialCapture.shared.observation,')
    recorder = next(path for path in files if path.name == "HorizonRecorder.swift")
    source = recorder.read_text()
    for signature, argument in (("func note(_ event: HorizonEvent) {", "event"),
                                ("func recordBranches(_ value: HorizonInvocations) {", "value")):
        source = omissions.replace_once(source, signature, signature + f"\n        PartialCapture.shared.observe({argument})")
    local = work / recorder.name
    local.write_text(source)
    return code, [*(path for path in files if path != recorder), local, SWIFT]


def metrics(samples):
    rows = [r for r, _ in samples]
    scored = {}
    for policy in ("H10", "direct", "E", "W"):
        pairs = [tuple(replies[policy]) for _, replies in samples]
        counts = score_pair(rows, pairs)
        bad = excluded = uncertain = 0
        for row, pair in zip(rows, pairs, strict=True):
            actual = normalized(truth(row))
            errors = [r for r, t in zip(pair, actual, strict=True) if r is not None and r != t]
            bad += bool(errors)
            excluded += errors.count(NONE)
            uncertain += errors.count("uncertainDelivery")
        counts.update(wrongRuns=bad, falseNotCalled=excluded, wrongUncertainty=uncertain)
        if policy != "H10" and bad:
            raise ValueError("assigned a result not justified by the evidence")
        scored[policy] = counts
    return scored


def group_for(sites, omit):
    if not omit:
        return "complete"
    for kind in ("basal", "bolus"):
        matching = {k for k in sites if k.startswith(kind + ".")}
        if matching and matching.issubset(omit):
            return "hiddenCall"
    return "partial"


def series(work, cases, integrated, rules):
    linked = build_algorithm(work) if integrated else None
    originals = run_cases(work, cases, linked=linked)
    reference = {c["name"]: r for c, r in zip(cases, originals, strict=True)}
    if len(cases) != len(reference):
        raise ValueError("case names repeated")
    inputs = []
    for case, row in zip(cases, originals, strict=True):
        if not row.get("selected") and row["calls"]:
            raise ValueError("unexpected call before selection")
        for subset in subsets(places(normalized(truth(row)))):
            inputs.append(dict(case, omit=list(subset)))
    control = run_cases(work, inputs, release=False, linked=linked)
    active = run_cases(work, inputs, release=False, enabled=True, linked=linked, observer_variant=capture)
    groups = defaultdict(list)
    wrong = {}
    before = 0
    words = set()
    for i, (case, off, on) in enumerate(zip(inputs, control, active, strict=True), 1):
        row, trace = split(on)
        if off != reference[case["name"]] or row != split(off)[0] or int(trace["run"]) != i:
            raise ValueError("changed execution or mixed run")
        actual = normalized(truth(row))
        observed = trace["evidence"]
        current = answers(trace)
        if not row.get("selected"):
            if "+" in observed or current != actual:
                raise ValueError("unexpected preselection result")
            before += 1
            continue
        terminal = next((FAILURES[r] for r in actual if r in FAILURES), "S")
        sites = places(actual)
        if observed != word(sites, terminal, case["omit"]):
            raise ValueError("Swift observations do not match independently recorded calls minus losses")
        words.add(observed)
        group = group_for(sites, case["omit"])
        replies = dict(H10=current, **rules[observed])
        if "E" not in replies or (not case["omit"] and current != actual):
            raise ValueError("incompatible reference or changed control")
        if "uncertainDelivery" in actual and "uncertainDelivery" not in current and trace["unverified"] != "true":
            raise ValueError("H10 lost the unassigned signal")
        groups[group].append((row, replies))
        if any(r is not None and r != t for r, t in zip(current, actual, strict=True)):
            # One representative per conflicting pattern. No treatment values or identifiers.
            key = observed, actual, current
            wrong.setdefault(key, dict(name=case["name"], omit=case["omit"], observed=observed,
                                       actual=list(actual), H10=list(current), E=replies["E"], W=replies["W"]))
    return dict(referenceRuns=len(cases), variants=len(inputs), preselection=before, words=len(words),
                groups={group: metrics(samples) for group, samples in groups.items()}, examples=list(wrong.values()))


def evaluate():
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        rules, model = run_rules(Path(tmp))
    report = dict(reference=BASE, executionDifferences=0, model=model)
    for label, inputs in (("H1", primary()), ("H5", [c for c, _ in connected.cases()])):
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            report[label] = series(Path(tmp), inputs, label == "H5", rules)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="record a reviewed H11 result")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, sort_keys=True, indent=2, ensure_ascii=False) + "\n")
    elif measured != json.loads(REPORT.read_text()):
        raise RuntimeError(f"review differences from {REPORT.name}")
    print("H11: observations per model", measured["model"]["wordCounts"])
    for label in ("H1", "H5"):
        entry = measured[label]
        print(label, entry["referenceRuns"], "controls,", entry["variants"], "total runs in each research build")
        for group, policies in entry["groups"].items():
            print(group, {k: (v["correct"], v["unknown"], v["wrong"]) for k, v in policies.items()})
