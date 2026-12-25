"""Run H1 on the reference, the disabled build, and the active research code."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import tempfile

from extract import MANAGER, OPEN_APS, RING, run_cases
from frosty import BASE, BUILD, LAB, ROOT, build_algorithm
from matrix import KINDS, challenges, fixture_cases, oracle, primary, score, truth

REPORT = LAB.parent / "Results" / "H1.json"
STATUS_VIEW = "Trio/Sources/Modules/Home/View/Header/LoopStatusView.swift"
DEVICE = "Trio/Sources/APS/DeviceDataManager.swift"


def disabled_bytes(code):
    """Only flat opt-in blocks are supported. Preserve every other byte, including CRLF."""
    reconstructed = []
    inside = False
    enabled_only = False
    for line in code.splitlines(keepends=True):
        directive = line.strip()
        if inside and directive.startswith((b"#if ", b"#elseif")):
            raise ValueError("nested or alternative feature flag")
        if directive == b"#if TRIO_HORIZON":
            inside = enabled_only = True
        elif inside and directive == b"#else":
            if not enabled_only:
                raise ValueError("duplicate #else")
            enabled_only = False
        elif inside and directive == b"#endif":
            inside = enabled_only = False
        elif not enabled_only:
            reconstructed.append(line)
    if inside:
        raise ValueError("unclosed feature flag")
    return b"".join(reconstructed)


def verify_disabled_source(rel):
    """The observer may add flag blocks. Reject any other change to the original source."""
    original = subprocess.check_output(["git", "show", f"{BASE}:{rel}"], cwd=ROOT)
    if disabled_bytes((ROOT / rel).read_bytes()) != original:
        raise ValueError(f"{rel}: disabled source differs from {BASE}")


def split(row):
    return {k: v for k, v in row.items() if k != "trace"}, row["trace"]


def normalized(values):
    # The driver double names the specific generic error it injects.
    # The observer intentionally makes no claim about the cause of an arbitrary thrown error.
    return tuple("error" if v == "communication" else v for v in values)


def answers(row):
    return tuple(None if row[k] in ("unknown", "pending") else row[k] for k in KINDS)


def score_pair(results, replies):
    # "communication" is the test driver's generic failure category for this matrix.
    return score(results, [tuple("communication" if x == "error" else x for x in pair) for pair in replies])


def check_io(case, old, control, research, index):
    ordinary, trace = split(research)
    label = case["name"]
    if old != control or ordinary != split(old)[0]:
        raise RuntimeError(f"{label}: different execution at driver, storage or finalization boundary")
    if int(trace["run"]) != index or trace["outcome"] in ("inProgress", "incomplete"):
        raise RuntimeError(f"{label}: missing or crossed trace {trace}")
    if not old.get("selected"):
        link = "notRead"
    elif case["condition"] == "missing-id":
        link = "missing"
    else:
        link = "same" if old["selected"] == "new" else "different"
    if trace["link"] != link or (trace["saveFailed"] == "true") != (case["condition"] == "save-fails"):
        raise RuntimeError(f"{label}: row identity or store indication incorrect")
    return trace


def analyze(cases, results, observations):
    baseline, extended = (oracle(cases, results, extra) for extra in (False, True))
    actual = [answers(rec) for rec in observations]
    scores = {
        "status": score(results, baseline),
        "extended": score(results, extended),
        "horizon": score_pair(results, actual),
    }
    details = []
    for case, row, trace, a, b, c in zip(cases, results, observations, baseline, extended, actual, strict=True):
        details.append(dict(
            case=case, truth=normalized(truth(row)), status=normalized(a), extended=normalized(b), horizon=c,
            ring=row["ring"], visibleRow=(row.get("shown") or {}).get("key"),
            loopAge=row.get("loopAge"), failure="error" in row, outcome=trace["outcome"], link=trace["link"],
            saveFailed=trace["saveFailed"] == "true", selected=row.get("selected"), reported=row.get("reported")
        ))
    if scores["horizon"]["wrong"]:
        raise RuntimeError("Horizon misattributed a result")
    return dict(scores=scores, cases=details)


def paired(cases, integrated=False):
    for path in (MANAGER, OPEN_APS, STATUS_VIEW, DEVICE, RING):
        verify_disabled_source(path)
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        linked = build_algorithm(Path(tmp)) if integrated else None
        base = run_cases(Path(tmp), cases, linked=linked)
        control = run_cases(Path(tmp), cases, release=False, linked=linked)
        research = run_cases(Path(tmp), cases, release=False, enabled=True, linked=linked)
    receipts = [check_io(*args, i) for i, args in enumerate(zip(cases, base, control, research, strict=True), 1)]
    return base, receipts


def evaluate():
    groups = {"primary": primary(), "edges": list(challenges()), "shapes": list(fixture_cases())}
    cases = [c for group in groups.values() for c in group]
    if [len(g) for g in groups.values()] != [48, 40, 14]:
        raise RuntimeError("unplanned matrix change")
    base, receipts = paired(cases)
    report = {"reference": BASE, "pairedRuns": len(cases), "executionDifferences": 0}
    start = 0
    for key, tests in groups.items():
        end = start + len(tests)
        group = analyze(tests, base[start:end], receipts[start:end])
        if key != "primary":
            # The supplementary series aren't balanced experiments in distinguishability.
            group["scores"] = {"horizon": group["scores"]["horizon"]}
            for row in group["cases"]:
                del row["status"], row["extended"]
        report[key] = group
        start = end
    scores = report["primary"]["scores"]
    if scores["horizon"]["correct"] <= scores["extended"]["correct"]:
        raise RuntimeError("no technical advantage over the existing-data alternative")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the Horizon report after review")
    args = parser.parse_args()
    report = evaluate()
    if args.write:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    if json.loads(json.dumps(report)) != json.loads(REPORT.read_text()):
        raise SystemExit("H1 differs from the checked-in report")
    print(f"{report['pairedRuns']} matched executions per build. No differences at the observed boundaries.")
    for key, stats in report["primary"]["scores"].items():
        print(key, stats)
    print("Link status in challenges:", dict(Counter(c["link"] for c in report["edges"]["cases"])))
