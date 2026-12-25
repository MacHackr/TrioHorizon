"""H10. Omit only observation sites in temporary Swift copies before numbering."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import tempfile

import connected
from extract import APP, assemble, run_cases
from frosty import BASE, BUILD, LAB, ROOT, build_algorithm, git
from matrix import primary, truth
from replay import answers, normalized, score_pair, split

BEFORE = "a721139eec8868e6824b45cb316d1b6c0b6ab644"
H10 = "7eb820f645f304b120668dec174e2dc4227f5e19"
INITIAL = LAB.parent / "Results/H10-before.json"
REPORT = LAB.parent / "Results/H10.json"


def replace_once(program, source, replacement):
    if program.count(source) != 1:
        raise ValueError(f"review observation site {source}")
    return program.replace(source, replacement)


def previous_files(work, revision=BEFORE):
    relative = APP.relative_to(ROOT)
    names = git("ls-tree", "-r", "--name-only", revision, "--", str(relative / "Core"),
                str(relative / "HorizonMonitor.swift")).splitlines()
    folder = work / ("previous-" + revision)
    folder.mkdir()
    files = []
    for path in names:
        local = folder / Path(path).name
        local.write_text(git("show", f"{revision}:{path}"))
        files.append(local)
    return files


def silence_sites(code):
    code = replace_once(code, "let hiddenOutcome: Bool?", "let hiddenOutcome: Bool?\n    let omit: [String]?")
    code = replace_once(code, '"basal": record.basal.rawValue,',
                        '"unverified": String(record.hasUnverifiedSignal), "basal": record.basal.rawValue,')
    for command in ("basal", "bolus"):
        for stage in ("calling", "returned"):
            site = f"HorizonRun.current?.note(.{stage}(.{command}))"
            conditional = f'if input.omit?.contains("{command}.{stage}") != true {{ {site} }}'
            code = replace_once(code, site, conditional)
    return code


def previous(work, integrated):
    return silence_sites(assemble(False, integrated, revision=BEFORE)), previous_files(work)


def with_branches(work, integrated, revision):
    code = silence_sites(assemble(False, integrated, revision=revision))
    for kind in ("basal", "bolus"):
        site = f"entered.{kind} = true"
        code = replace_once(code, site, f'if input.omit?.contains("{kind}.branch") != true {{ {site} }}')
    check = "horizon?.recordBranches(entered)"
    code = replace_once(code, check, f'if input.omit?.contains("branches") != true {{ {check} }}')
    if revision:
        return code, previous_files(work, revision)
    return code, [*sorted((APP / "Core").glob("*.swift")), APP / "HorizonMonitor.swift"]


def h10(work, integrated):
    return with_branches(work, integrated, revision=H10)


def extra_failures(cases, originals):
    missing, common = [], []
    for case, row in zip(cases, originals, strict=True):
        if row.get("selected"):
            missing.append(dict(case, omit=["branches"]))
        for call in row["calls"]:
            kind = call["kind"]
            removed = [kind + ".branch", kind + ".calling"]
            if call["result"] == "returned":
                removed.append(kind + ".returned")
            common.append(dict(case, omit=removed))
    return missing, common


def variants(cases, originals):
    for case, row in zip(cases, originals, strict=True):
        sites = []
        for call in row["calls"]:
            sites.append(call["kind"] + ".calling")
            if call["result"] == "returned":
                sites.append(call["kind"] + ".returned")
        for size in range(len(sites) + 1):
            for subset in combinations(sites, size):
                yield dict(case, omit=list(subset))


def compare(inputs, reference, output):
    results, traces = [], []
    for case, item in zip(inputs, output, strict=True):
        row, trace = split(item)
        if row != split(reference[case["name"]])[0]:
            raise ValueError(case["name"] + ": changed execution")
        results.append(row)
        traces.append(trace)
    actual = [answers(t) for t in traces]
    metrics = score_pair(results, actual)
    wrong = []
    excluded = misattributed = mentions = warnings = 0
    for case, row, trace, reply in zip(inputs, results, traces, actual, strict=True):
        key = normalized(truth(row))
        if not case["omit"] and reply != key:
            raise ValueError("complete control changed")
        if "uncertainDelivery" in key:
            mentions += 1
            if "uncertainDelivery" not in reply and trace["unverified"] != "true":
                raise ValueError("uncertain reply lost without an unverified indication")
        warnings += trace["unverified"] == "true"
        errors = [(r, t) for r, t in zip(reply, key, strict=True) if r is not None and r != t]
        if errors:
            wrong.append(dict(name=case["name"], omit=case["omit"], expected=list(key), received=list(reply)))
            excluded += sum(r == "notCalled" for r, _ in errors)
            misattributed += sum(r == "uncertainDelivery" for r, _ in errors)
    metrics.update(wrongRuns=len(wrong), falseNotCalled=excluded, wrongUncertainty=misattributed,
                   incomingUncertainty=mentions, unverifiedWarnings=warnings)
    return dict(counts=metrics, wrong=wrong)


def partition(inputs, reference, output):
    if any(int(r["trace"]["run"]) != i for i, r in enumerate(output, 1)):
        raise ValueError("unexpected run index")

    def group(affected):
        selected = [(c, r) for c, r in zip(inputs, output, strict=True) if bool(c["omit"]) == affected]
        cases, rows = zip(*selected, strict=True)
        return compare(cases, reference, rows)

    return dict(complete=group(False), omissions=group(True))


def series(cases, integrated, historic):
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        linked = build_algorithm(work) if integrated else None
        originals = run_cases(work, cases, linked=linked)
        reference = {c["name"]: r for c, r in zip(cases, originals, strict=True)}
        if len(reference) != len(cases):
            raise ValueError("case names must be distinct")
        inputs = list(variants(cases, originals))
        control = run_cases(work, inputs, release=False, linked=linked)
        if any(reference[c["name"]] != r for c, r in zip(inputs, control, strict=True)):
            raise ValueError("disabled build changed")
        old = run_cases(work, inputs, release=False, enabled=True, linked=linked, observer_variant=previous)
        if partition(inputs, reference, old) != historic:
            raise ValueError(f"prior counterexamples no longer reproducible from {BEFORE}")
        missing, common = extra_failures(cases, originals)
        combined = inputs + missing + common
        output = run_cases(work, combined, release=False, enabled=True, linked=linked, observer_variant=h10)
    if any(int(r["trace"]["run"]) != i for i, r in enumerate(output, 1)):
        raise ValueError("unexpected run index")
    offset = len(inputs) + len(missing)
    report = partition(inputs, reference, output[:len(inputs)])
    if report["complete"] != historic["complete"]:
        raise ValueError("originally intact attempt changed")
    report["missingBranchReport"] = compare(missing, reference, output[len(inputs):offset])
    report["sharedLoss"] = compare(common, reference, output[offset:])
    for name in ("omissions", "missingBranchReport"):
        metrics = report[name]["counts"]
        if metrics["unknown"] != metrics["questions"] or metrics["incomingUncertainty"] != metrics["unverifiedWarnings"]:
            raise ValueError("incomplete observations were attributed to a command")
    return report


def evaluate():
    BUILD.mkdir(parents=True, exist_ok=True)
    prior = json.loads(INITIAL.read_text())
    if prior["previous"] != BEFORE or prior["reference"] != BASE:
        raise ValueError("reference mismatch")
    return dict(reference=BASE, previous=BEFORE, executionDifferences=0, H1=series(primary(), False, prior["H1"]),
                H5=series([c for c, _ in connected.cases()], True, prior["H5"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="record the H10 observer after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    elif measured != json.loads(REPORT.read_text()):
        raise RuntimeError(f"review differences from {REPORT.name}")
    for dataset in ("H1", "H5"):
        for group, result in measured[dataset].items():
            print(dataset, group, result["counts"])
