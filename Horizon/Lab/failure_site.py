"""H12. Require positive knowledge of a callback's error site, then perturb that evidence."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import tempfile

import connected
from extract import run_cases
from frosty import BASE, BUILD, LAB, build_algorithm
from matrix import primary, truth
import omissions
from partial import FAILURES, OBSERVER, REPORT as H11, group_for, places, subsets
from replay import answers, normalized, score_pair, split

REPORT = LAB.parent / "Results/H12.json"
H12_OBSERVER = "509db83cbc0070f1ceeefd0ad91116f79609c2f5"


def inject(work, integrated, revision=H12_OBSERVER):
    # The switches live in the temporary replay. Capture them before the
    # asynchronous boundary just as we capture the observation's identity.
    code, files = omissions.with_branches(work, integrated, revision=revision)
    code += "\nenum SiteProbe { @TaskLocal static var defects: [String] = [] }\n"
    code = omissions.replace_once(code, "results.append(await fixture.run())",
                                  "results.append(await SiteProbe.$defects.withValue(input.omit ?? []) { await fixture.run() })")
    if code.count("let callbackRun = ") != 2:
        raise ValueError("review the two captures")
    code = code.replace("let callbackRun = ", "let defects = SiteProbe.defects\n                let callbackRun = ")
    for kind, other in (("basal", "bolus"), ("bolus", "basal")):
        code = omissions.replace_once(code, f"callbackRun?.recordFailure(.{kind})",
                                      'if !defects.contains("absent") { callbackRun?.recordFailure('
                                      f'defects.contains("swapped") ? .{other} : .{kind}) }}')
    return code, files


def variants(cases, originals):
    for case, row in zip(cases, originals, strict=True):
        pair = normalized(truth(row))
        sites = places(pair)
        for omit in subsets(sites):
            group = group_for(sites, omit) if row.get("selected") else "before"
            yield group, dict(case, omit=list(omit))
            if any(r in FAILURES for r in pair):
                for defect in ("absent", "swapped"):
                    yield defect, dict(case, omit=[*omit, defect])


def counts(samples):
    rows, replies, unverified = zip(*samples, strict=True)
    stats = score_pair(rows, replies)
    excluded = wrong_site = uncertain = incorrect_runs = received = 0
    for row, pair, warning in samples:
        key = normalized(truth(row))
        errors = [r for t, r in zip(key, pair, strict=True) if r is not None and r != t]
        incorrect_runs += bool(errors)
        excluded += errors.count("notCalled")
        wrong_site += sum(r in FAILURES for r in errors)
        uncertain += errors.count("uncertainDelivery")
        received += "uncertainDelivery" in key
        if warning != ("uncertainDelivery" in key and "uncertainDelivery" not in pair):
            raise ValueError("unattributed signal missing or spurious")
    if stats["wrong"] != excluded + wrong_site:
        raise ValueError("unexpected assertion of a successful return")
    stats.update(wrongRuns=incorrect_runs, falseNotCalled=excluded, wrongErrorSite=wrong_site,
                 wrongUncertainty=uncertain, unverified=sum(unverified), incomingUncertainty=received)
    return stats


def series(work, cases, integrated, previous):
    linked = build_algorithm(work) if integrated else None
    originals = run_cases(work, cases, linked=linked)
    controls = run_cases(work, cases, release=False, linked=linked)
    if originals != controls:
        raise ValueError("control differs from the release")
    ref = {c["name"]: row for c, row in zip(cases, originals, strict=True)}
    if len(cases) != len(ref):
        raise ValueError("cases not unique")
    labels, inputs = zip(*variants(cases, originals), strict=True)
    outputs = run_cases(work, inputs, release=False, enabled=True, linked=linked, observer_variant=inject)
    groups = defaultdict(list)
    examples = {}
    recovered = []
    for i, (label, case, output) in enumerate(zip(labels, inputs, outputs, strict=True), 1):
        row, trace = split(output)
        if int(trace["run"]) != i or row != split(ref[case["name"]])[0]:
            raise ValueError("unexpected side effect or run")
        answer = answers(trace)
        unverified = trace["unverified"] == "true"
        groups[label].append((row, answer, unverified))
        actual = normalized(truth(row))
        if not case["omit"] and actual != answer:
            raise ValueError("intact control failed")
        if any(r is not None and r != t for r, t in zip(answer, actual, strict=True)):
            examples.setdefault((label, actual, answer), dict(group=label, name=case["name"], omit=case["omit"],
                                                             truth=list(actual), response=list(answer)))
        if label == "hiddenCall" and set(case["omit"]) == {"basal.returned", "bolus.calling", "bolus.branch"}:
            if answer != (None, None):
                raise ValueError("H11 counterexample still attributed")
            recovered.append(dict(name=case["name"], unverified=unverified))
    scores = {label: counts(sample) for label, sample in groups.items()}
    for group in ("complete", "partial", "hiddenCall"):
        if scores[group]["runs"] != previous["groups"][group]["H10"]["runs"]:
            raise ValueError("different H11 case counts")
    if scores["before"]["runs"] != previous["preselection"] or not recovered:
        raise ValueError("incomplete coverage")
    for group, stats in scores.items():
        if group != "swapped" and stats["wrongErrorSite"]:
            raise ValueError("attributed a failure to the wrong call under omissions")
    if scores["absent"]["unknown"] != scores["absent"]["questions"]:
        raise ValueError("claims without a corroborating failure callback")
    return dict(controls=len(cases), active=len(inputs), groups=scores, counterexamples=list(examples.values()),
                withheldOnH11Transition=recovered)


def evaluate():
    old = json.loads(H11.read_text())
    if old["reference"] != BASE:
        raise ValueError("wrong H11 release")
    report = dict(reference=BASE, previous=OBSERVER, executionDifferences=0)
    BUILD.mkdir(parents=True, exist_ok=True)
    for label, cases in (("H1", primary()), ("H5", [c for c, _ in connected.cases()])):
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            report[label] = series(Path(tmp), cases, label == "H5", old[label])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="save reviewed H12 results")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    elif measured != json.loads(REPORT.read_text()):
        raise RuntimeError(f"review differences from {REPORT.name}")
    for label in ("H1", "H5"):
        print(label, measured[label]["active"], "active runs")
        for group, value in measured[label]["groups"].items():
            print(group, [value[k] for k in ("runs", "correct", "unknown", "wrong", "wrongErrorSite",
                                              "wrongUncertainty", "unverified")])
