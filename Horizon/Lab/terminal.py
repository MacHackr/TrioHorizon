"""H15. Omit an observation at selection or at the unnumbered exit of the observer."""
import argparse
from collections import Counter, defaultdict
from functools import partial
import json
from pathlib import Path
import tempfile

import connected
from extract import run_cases
from frosty import BASE, BUILD, LAB, build_algorithm
from matrix import primary, truth
import negative_evidence
from omissions import replace_once
from replay import answers, normalized, score_pair, split

H14 = "10377ccf25328b4fc1cc4f953fefca9afaa0748f"
H15 = "dec69115a2184d318ce3b453c4d5ee629f4c6888"
BEFORE = LAB.parent / "Results/H15-before.json"
REPORT = LAB.parent / "Results/H15.json"


def inject(work, integrated, old, revision=H15):
    code, files = negative_evidence.inject(work, integrated, revision=H14 if old else revision)
    selection = 'context.name = "setValues"\n        #if TRIO_HORIZON\n            let observation = '
    code = replace_once(code, selection + "HorizonRun.current",
                        selection + 'SiteProbe.defects.contains("selection") ? nil : HorizonRun.current')
    # Local copies only. Interrupt the emission, never the number assignment or receiver.
    recorder = next(path for path in files if path.name == "HorizonRecorder.swift")
    source = recorder.read_text()
    if old:
        source = replace_once(source, "if !agrees { note(.unconfirmedCalls) }",
                              'if !agrees && !SiteProbe.defects.contains("first") { note(.unconfirmedCalls) }')
        source = replace_once(source, "note(terminal)",
                              'if !SiteProbe.defects.contains("last") && '
                              '!(agrees && SiteProbe.defects.contains("first")) { note(terminal) }')
    else:
        source = replace_once(source, "note(outcome)",
                              'if !SiteProbe.defects.contains("last") && '
                              '!SiteProbe.defects.contains("first") { note(outcome) }')
    local = work / ("previous.swift" if old else "current.swift")
    local.write_text(source)
    return code, [*(path for path in files if path != recorder), local]


def variants(cases, originals, integrated):
    if integrated:
        for case, row in zip(cases, originals, strict=True):
            yield "complete", dict(case, omit=[])
            if not row.get("selected"):
                continue
            lost = ["branches"]
            for call in row["calls"]:
                lost.append(call["kind"] + ".calling")
                lost.append(call["kind"] + ".returned" if call["result"] == "returned" else "absent")
            yield "first", dict(case, omit=[*lost, "first"])
            yield "selection", dict(case, omit=[*lost, "selection"])
    else:
        for label, item in negative_evidence.variants(cases, originals):
            if label in ("swapped", "falseSkip"):
                continue
            if label == "before":
                yield label, item
                continue
            for selection in ([], ["selection"]):
                for which in ([], ["first"], ["last"]):
                    extra = selection + which
                    yield ("+".join(extra) or "intactExit"), dict(item, omit=item["omit"] + extra)


def count(samples):
    results = score_pair([row for row, *_ in samples], [pair for _, pair, _ in samples])
    uncertain = Counter(right=0, wrong=0, unassigned=0, lost=0)
    wrong_runs = false_absence = wrong_site = 0
    for row, pair, unverified in samples:
        actual = normalized(truth(row))
        errors = [v for v, t in zip(pair, actual, strict=True) if v is not None and v != t]
        wrong_runs += bool(errors)
        false_absence += errors.count("notCalled")
        wrong_site += sum(v in ("error", "uncertainDelivery") for v in errors)
        typed = "uncertainDelivery" in pair
        if typed and unverified:
            raise ValueError("ambiguous treatment of uncertainty")
        if "uncertainDelivery" not in actual:
            if typed or unverified:
                raise ValueError("spurious uncertainty")
        elif typed:
            uncertain["wrong" if "uncertainDelivery" in errors else "right"] += 1
        else:
            uncertain["unassigned" if unverified else "lost"] += 1
    if results["wrong"] != false_absence + wrong_site:
        raise ValueError("unexpected assertion of success")
    return dict(results, wrongRuns=wrong_runs, falseNotCalled=false_absence, wrongErrorSite=wrong_site,
                uncertainty=dict(uncertain))


def measure(work, cases, integrated, old, revision=H15):
    linked = build_algorithm(work) if integrated else None
    originals = run_cases(work, cases, linked=linked)
    if originals != run_cases(work, cases, release=False, linked=linked):
        raise ValueError("execution changed without monitoring")
    expected = {case["name"]: row for case, row in zip(cases, originals, strict=True)}
    labels, inputs = zip(*variants(cases, originals, integrated), strict=True)
    if len(inputs) != (206 if integrated else 7032) or len(expected) != len(cases):
        raise ValueError("mismatched study design")
    outputs = run_cases(work, inputs, release=False, enabled=True, linked=linked,
                        observer_variant=partial(inject, old=old, revision=revision))
    groups = defaultdict(list)
    examples = {}
    for i, (label, case, output) in enumerate(zip(labels, inputs, outputs, strict=True), 1):
        row, trace = split(output)
        if int(trace["run"]) != i or row != split(expected[case["name"]])[0]:
            raise ValueError(f"side effect or run mismatch at {i}")
        pair = answers(trace)
        actual = normalized(truth(row))
        unverified = trace["unverified"] == "true"
        if not case["omit"] and actual != pair:
            raise ValueError(f"intact result changed at {i}")
        if "selection" in case["omit"] and trace["link"] != "notRead":
            raise ValueError("selection still observed")
        if "last" in case["omit"] and any(pair):
            raise ValueError("unexpected conclusion without final event")
        if "first" in case["omit"] and not old and any(pair):
            raise ValueError("unexpected result with sole terminal event missing")
        groups[label].append((row, pair, unverified))
        if any(v is not None and v != t for v, t in zip(pair, actual, strict=True)):
            examples.setdefault((label, actual, pair), dict(group=label, name=case["name"], defects=case["omit"],
                                                           truth=list(actual), response=list(pair)))
    scores = {key: count(samples) for key, samples in groups.items()}
    for key, group in scores.items():
        if group["uncertainty"]["lost"] and "first" not in key and "last" not in key:
            raise ValueError("uncertainty lost with intact completion")
        if not old and group["wrong"]:
            raise ValueError("false claim after protection")
    if not integrated:
        prior = json.loads(negative_evidence.REPORT.read_text())["H1"]
        intact = scores["intactExit"]
        if (intact["wrong"] or intact["correct"] != prior["groups"]["complete"]["correct"]
                or intact["unknown"] != prior["omissions"]["unknown"]):
            raise ValueError("changed H14 outcomes")
    return dict(controls=len(cases), active=len(inputs), groups=scores, counterexamples=list(examples.values()))


def evaluate(old, revision=H15):
    BUILD.mkdir(parents=True, exist_ok=True)
    report = dict(reference=BASE, previous=H14, executionDifferences=0)
    for label, cases in (("H1", primary()), ("H5", [c for c, _ in connected.cases()])):
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            report[label] = measure(Path(tmp), cases, label == "H5", old, revision=revision)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="save reviewed H15 report")
    parser.add_argument("--before-only", action="store_true", help="verify the archived H14 counterexamples only")
    args = parser.parse_args()
    measured = evaluate(True)
    if measured != json.loads(BEFORE.read_text()):
        raise RuntimeError("H14 negative controls changed")
    if args.before_only:
        print("Reproduced 7032 H1 and 206 H5 trials at the H14 revision.")
        raise SystemExit(0)
    result = evaluate(False)
    if args.write:
        REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    if result != json.loads(REPORT.read_text()):
        raise RuntimeError("H15 changed")
    print("H15: 7032 H1 and 206 H5 trials each with both observers")
    for label in ("H1", "H5"):
        for key, row in result[label]["groups"].items():
            print(label, key, row)
