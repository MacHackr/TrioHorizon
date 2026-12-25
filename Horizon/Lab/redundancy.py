"""H16. Measure the uncertainty indication repeated in the existing report."""
import argparse
from collections import defaultdict
from functools import partial
import json
from pathlib import Path
import tempfile

import connected
from extract import run_cases
from frosty import BASE, BUILD, LAB, build_algorithm
from matrix import primary, truth
from omissions import replace_once
from replay import answers, normalized, split
import stress
import terminal

REPORT = LAB.parent / "Results/H16.json"
PATTERNS = {"intact": [], "exit": ["first"], "report": ["post"], "both": ["first", "post"]}


def instrument(work, integrated, previous):
    code, files = terminal.inject(work, integrated, old=False, revision=terminal.H15 if previous else None)
    # Each fixture is awaited before the next starts. Count emitted sequence numbers at the sender.
    code += "\nenum Emitted { static var count = 0 }\n"
    code = replace_once(code, '"run": String(record.id),',
                        '"run": String(record.id), "emitted": String(Emitted.count),')
    recorder = next(path for path in files if path == work / "current.swift")
    source = replace_once(recorder.read_text(), "note(event)",
                          'if !SiteProbe.defects.contains("post") { note(event) }')
    source = replace_once(source, "enqueue(frame)", "Emitted.count = frame.index + 1\n        enqueue(frame)")
    recorder.write_text(source)
    return code, files


def paired(work, cases, integrated):
    linked = build_algorithm(work) if integrated else None
    originals = run_cases(work, cases, linked=linked)
    if originals != run_cases(work, cases, release=False, linked=linked):
        raise ValueError("execution changed with the observer off")
    labels, inputs, truth_rows = zip(*(
        (key, dict(case, omit=defects), row)
        for case, row in zip(cases, originals, strict=True) for key, defects in PATTERNS.items()
    ), strict=True)
    programs = [run_cases(work, inputs, release=False, enabled=True, linked=linked,
                          observer_variant=partial(instrument, previous=before)) for before in (True, False)]
    groups = defaultdict(list)
    for i, (label, original, past, current) in enumerate(zip(labels, truth_rows, *programs, strict=True), 1):
        a, t = split(past)
        b, u = split(current)
        if a != split(original)[0] or a != b or int(t["run"]) != i or int(u["run"]) != i:
            raise ValueError("different execution, original response or numbering")
        if {k: v for k, v in t.items() if k != "unverified"} != {k: v for k, v in u.items() if k != "unverified"}:
            raise ValueError("unexpected change beyond the unassigned indication")
        if label == "intact":
            size = int(u["emitted"])
        if int(u["emitted"]) != size - len(PATTERNS[label]):
            raise ValueError("unexpected number of events")
        pair = answers(u)
        actual = normalized(truth(original))
        uncertain = "uncertainDelivery" in actual
        if label in ("intact", "report") and pair != actual:
            raise ValueError("missing or incorrect attribution with intact exit")
        if (u["mark"] != "pending") != (label == "intact"):
            raise ValueError("unverified mark")
        if ((u["outcome"] == "incomplete") != (label == "exit")
                or (u["outcome"] == "inProgress") != (label == "both")):
            raise ValueError("unexpected outcome under message loss")
        if (t["unverified"] != "false"
                or (u["unverified"] == "true") != (label == "exit" and uncertain)):
            raise ValueError("unexpected or missing uncertainty indication")
        groups[label].append((original, pair, u))
    results = {}
    for key, observations in groups.items():
        stats = terminal.count([(row, pair, u["unverified"] == "true") for row, pair, u in observations])
        prior = terminal.count([(row, pair, False) for row, pair, _ in observations])
        if stats["wrong"] or stats["uncertainty"]["wrong"]:
            raise ValueError("false claim under omissions")
        results[key] = dict(stats, previousUncertainty=prior["uncertainty"],
                            emittedPerProgram=sum(int(t["emitted"]) for _, _, t in observations),
                            openRuns=sum(t["outcome"] == "inProgress" for _, _, t in observations),
                            incompleteRuns=sum(t["outcome"] == "incomplete" for _, _, t in observations))
    return results


def additional():
    report = {}
    BUILD.mkdir(parents=True, exist_ok=True)
    for label, cases in (("H1", primary()), ("H5", [c for c, _ in connected.cases()])):
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            report[label] = paired(Path(tmp), cases, label == "H5")
    return report


def assemble(repeated, controls, campaign):
    previous = json.loads(terminal.REPORT.read_text())
    if previous["reference"] != BASE or previous["previous"] != terminal.H14:
        raise ValueError("review H15")
    for label in ("H1", "H5"):
        for key, result in repeated[label]["groups"].items():
            old = previous[label]["groups"][key]
            if any(v != old[k] for k, v in result.items() if k != "uncertainty"):
                raise ValueError("changed attribution with identical inputs")
            received, former = result["uncertainty"], old["uncertainty"]
            if (received["lost"] or received["wrong"] or received["right"] != former["right"]
                    or received["unassigned"] != former["unassigned"] + former["lost"]):
                raise ValueError("uncertainty changed despite intact report")
    historic = json.loads(stress.REPORT.read_text())
    substitutions = historic.pop("undetectedPayloadChanges")
    if any(campaign[k] != historic[k] for k in historic):
        raise ValueError("the H3b control cases changed")
    for key in ("wrongBeforeReport", "exitMismatch", "reportMismatch", "undetectedJointChanges"):
        if campaign[key] != substitutions:
            raise ValueError("incomplete H3b substitution replay")
    return dict(reference=BASE, previous=terminal.H15, executionDifferences=0, campaign=campaign,
                controls=controls, repeated={k: repeated[k] for k in ("H1", "H5")})


def evaluate():
    repeated = terminal.evaluate(False, revision=None)
    return assemble(repeated, additional(), stress.evaluate(historical=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="save reviewed H16 report")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if measured != json.loads(REPORT.read_text()):
        raise RuntimeError("H16 changed")
    print("H16: H15 repeated, both reports present, single and double loss, and payload substitutions")
    for dataset, conditions in measured["controls"].items():
        for label, result in conditions.items():
            print(dataset, label, result)
