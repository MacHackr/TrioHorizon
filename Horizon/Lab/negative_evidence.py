"""H14. Test explicit negative branch evidence against omissions and valid but false reports."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import tempfile

import connected
import failure_site
from branch_source import check_active
from extract import MANAGER, run_cases
from frosty import BASE, BUILD, LAB, ROOT, build_algorithm
from matrix import primary, truth
from omissions import replace_once
from partial import FAILURES, NONE, places, subsets
from replay import answers, normalized, split, verify_disabled_source

REPORT = LAB.parent / "Results/H14.json"


def inject(work, integrated, revision=None):
    code, files = failure_site.inject(work, integrated, revision=revision)
    for kind in ("basal", "bolus"):
        skipped = f"entered.{kind} = false"
        code = replace_once(code, skipped, f'if input.omit?.contains("{kind}.skip") != true {{ {skipped} }}')
        code = replace_once(code, f"entered.{kind} = true",
                            f'entered.{kind} = input.omit?.contains("{kind}.falseSkip") != true')
    return code, files


def variants(cases, originals):
    # First the entire H12 panel, unchanged and in the original order.
    yield from failure_site.variants(cases, originals)
    for case, row in zip(cases, originals, strict=True):
        if not row.get("selected"):
            continue
        pair = normalized(truth(row))
        reached = list(places(pair))
        if pair[0] == NONE:
            reached.append("basal.skip")
        if pair[0] not in FAILURES and pair[1] == NONE:
            reached.append("bolus.skip")
        if any(value in FAILURES for value in pair):
            reached.append("absent")
        reached.append("branches")
        # H12 already contains the combinations which don't remove a skip or the whole record.
        for losses in subsets(reached):
            if "branches" in losses:
                yield "noRecord", dict(case, omit=list(losses))
            elif any(s.endswith(".skip") for s in losses):
                yield "noSkip", dict(case, omit=list(losses))
        # Deliberately corrupt a true decision while losing all of that call's direct observations.
        # This is not an omission. No changes to any command, return or driver response.
        for call in row["calls"]:
            kind = call["kind"]
            defects = [kind + ".falseSkip", kind + ".calling"]
            if call["result"] == "returned":
                defects.append(kind + ".returned")
            yield "falseSkip", dict(case, omit=defects)


def coverage(cases, originals, labels, inputs):
    # Independent cardinality check from the executed commands. A reached decision contributes
    # one mark even when the command did not run. Also count the one whole transmission.
    by_case = defaultdict(set)
    for label, item in zip(labels, inputs, strict=True):
        if label in ("falseSkip", "swapped"):
            continue
        defects = frozenset(item["omit"])
        seen = by_case[item["name"]]
        if defects in seen:
            raise ValueError(f"duplicate loss set for {item['name']}")
        seen.add(defects)
    for case, row in zip(cases, originals, strict=True):
        sites = set()
        if row.get("selected"):
            # Derive the number of reached decision points independently of the generator.
            first_failed = any(c["kind"] == "basal" and c["result"] != "returned" for c in row["calls"])
            for kind in (["basal"] if first_failed else ["basal", "bolus"]):
                call = next((c for c in row["calls"] if c["kind"] == kind), None)
                if call is None:
                    sites.add(f"{kind}.skip")
                else:
                    sites.update((kind + ".calling", kind + ".branch",
                                  kind + ".returned" if call["result"] == "returned" else "absent"))
            sites.add("branches")
        observed = by_case[case["name"]]
        if len(observed) != 2 ** len(sites) or any(not item <= sites for item in observed):
            raise ValueError(f"missing reachable loss set for {case['name']}")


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
    coverage(cases, originals, labels, inputs)
    outputs = run_cases(work, inputs, release=False, enabled=True, linked=linked, observer_variant=inject)
    groups = defaultdict(list)
    examples = {}
    for i, (label, case, output) in enumerate(zip(labels, inputs, outputs, strict=True), 1):
        row, trace = split(output)
        if int(trace["run"]) != i or row != split(ref[case["name"]])[0]:
            raise ValueError(f"unexpected side effect or run at {i}")
        answer = answers(trace)
        actual = normalized(truth(row))
        groups[label].append((row, answer, trace["unverified"] == "true"))
        if not case["omit"] and actual != answer:
            raise ValueError("intact control failed")
        if any(r is not None and r != t for r, t in zip(answer, actual, strict=True)):
            examples.setdefault((label, actual, answer), dict(group=label, name=case["name"], defects=case["omit"],
                                                             truth=list(actual), response=list(answer)))
    scores = {label: failure_site.counts(sample) for label, sample in groups.items()}
    for label, prior in previous["groups"].items():
        if scores[label]["runs"] != prior["runs"]:
            raise ValueError("different H12 case counts")
    for label in ("before", "complete"):
        if scores[label] != previous["groups"][label]:
            raise ValueError("different intact outcomes")
    omissions = [sample for label in ("partial", "hiddenCall", "absent", "noSkip", "noRecord")
                 for sample in groups[label]]
    total = failure_site.counts(omissions)
    if total["wrong"] or total["unverified"] != total["incomingUncertainty"]:
        raise ValueError("wrong conclusion or uncertainty lost under omissions")
    return dict(controls=len(cases), active=len(inputs), groups=scores, counterexamples=list(examples.values()),
                omissions=total)


def evaluate():
    verify_disabled_source(MANAGER)
    check_active((ROOT / MANAGER).read_bytes())
    old = json.loads(failure_site.REPORT.read_text())
    if old["reference"] != BASE:
        raise ValueError("wrong H12 reference")
    report = dict(reference=BASE, previous=failure_site.H12_OBSERVER, executionDifferences=0)
    BUILD.mkdir(parents=True, exist_ok=True)
    for label, cases in (("H1", primary()), ("H5", [c for c, _ in connected.cases()])):
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            report[label] = series(Path(tmp), cases, label == "H5", old[label])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="save reviewed H14 results")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if measured != json.loads(REPORT.read_text()):
        raise RuntimeError("H14 changed")
    for dataset in ("H1", "H5"):
        print(dataset, measured[dataset]["active"], "variants")
        for group, result in measured[dataset]["groups"].items():
            print(group, result)
