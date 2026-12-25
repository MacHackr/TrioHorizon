"""H8. Run the released APS alert producer up to the request boundary with a silent spy."""
import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import tempfile

from extract import MANAGER, OPEN_APS, between, member, run_cases
from frosty import BASE, BUILD, LAB, ROOT, git, source
from matrix import event, primary, truth
from replay import DEVICE, STATUS_VIEW, answers, check_io, verify_disabled_source
from signals import LOOPKIT

REPORT = LAB.parent / "Results" / "H8.json"
ALERTS = "Trio/Sources/Services/Alerts/TrioAlertCategory.swift"
ERRORS = ("error", "uncertain", "nested", "unack", "occluded")
STEPS = ("ok", "basal-error", "bolus-error", "basal-uncertain", "bolus-uncertain")


def adapter(release):
    def read(rel):
        return source(rel) if release else (ROOT / rel).read_text()

    if git("rev-parse", f"{BASE}:LoopKit").strip() != LOOPKIT or not (ROOT / "LoopKit/.git").exists():
        raise SystemExit("H8 requires the pinned LoopKit submodule")
    aps = read(MANAGER)
    classifier = read(ALERTS)
    if classifier != source(ALERTS) or classifier.count("import LoopKit\n") != 1:
        raise RuntimeError("review the changed alert classifier")
    chunks = {
        "loopkit": git("-C", "LoopKit", "show", f"{LOOPKIT}:LoopKit/DeviceManager/PumpManagerError.swift"),
        "apsError": between(aps, "enum APSError: LocalizedError", "// MARK: - Thread-safe loop serialization"),
        "classification": classifier.replace("import LoopKit\n", ""),
        "thresholds": between(aps, "private static let transientDwellThreshold:", "    /// Set by"),
        "errors": between(aps, "private func processError(", "    private func issueAlertForCategory("),
        "issue": member(aps, "private func issueAlertForError("),
        "describe": member(aps, "private func describeForAlert("),
    }
    template = (LAB / "AlertOutput.swift.in").read_text()
    for name, snippet in chunks.items():
        marker = "// LAB:" + name
        if template.count(marker) != 1:
            raise RuntimeError("missing insertion point " + name)
        template = template.replace(marker, snippet.replace("Date()", "LabClock.now"))
    if "// LAB:" in template:
        raise RuntimeError("unfilled insertion point")
    return "\n" + template


def variants():
    for stage, failure, requested in itertools.product(("basal", "bolus"), ERRORS, (False, True)):
        yield dict(event("both", f"{stage}-{failure}"), requested=requested)


def sequences():
    for series, steps in enumerate(itertools.product(STEPS, repeat=3)):
        for phase in steps:
            yield dict(event("both", phase), series=series, gap=300)


def boundaries():
    for gap in (59, 60, 61):
        for phase in ("basal-error", "bolus-error"):
            yield dict(event("both", phase), series=1000 + gap, gap=gap)


def requested_category(condition):
    if condition == "manual":
        return "manualTempBasalActive", "timeSensitive"
    if condition in ("ok", "suspended"):
        return None, None
    kind = condition.split("-")[1]
    if kind in ("uncertain", "nested", "unack"):
        return "deliveryUncertain", "critical"
    if kind == "occluded":
        return "occlusion", "critical"
    if kind == "error":
        return "commsTransient", "active"
    raise ValueError(condition)


def assess(label, cases, rows, traces):
    # Independent reference for this restricted experiment. Only one transient bucket exists.
    previous = elapsed = first = None
    counts, calls, mismatches = Counter(), Counter(), Counter()
    details = []
    for case, row, trace in zip(cases, rows, traces, strict=True):
        if previous is None or previous != case.get("series"):
            first = None
            elapsed = 0
        previous = case.get("series")
        elapsed += case.get("gap", 300)
        condition = case["condition"]
        category, level = requested_category(condition)
        output = row["alerts"]
        forwarded = category
        if category is None:
            first = None
        elif category == "commsTransient":
            if case.get("requested") or first is not None:
                first = None
            else:
                first = elapsed
                forwarded = None
        expected_count = {} if first is None else {"commsTransient": 1}
        expected_age = {} if first is None else {"commsTransient": elapsed - first}
        if output["count"] != expected_count or output["age"] != expected_age:
            raise RuntimeError(f"unexpected transient state at {condition}: {output}")
        if (row["effects"].count("lastError") != int(category is not None)
                or row["effects"].count("clearError") != int(category is None)):
            raise RuntimeError("unexpected lastError publication")
        issued = output["requests"]
        if len(issued) != int(forwarded is not None):
            raise RuntimeError(f"missing or extra request at {condition}")
        if issued:
            request = issued[0]
            key = {"managerIdentifier": "trio.aps", "alertIdentifier": forwarded}
            content = request["foregroundContent"]
            if (request["identifier"] != key or request["trigger"] != "immediate"
                    or request["interruptionLevel"] != level or content != request["backgroundContent"]
                    or not content["title"] or not content["body"] or content["acknowledgeActionButtonLabel"] != "OK"):
                raise RuntimeError(f"unexpected request at {condition}")
            calls[forwarded] += 1
        counts["withError" if category else "noError"] += 1
        if category and not forwarded:
            counts["held"] += 1

        # Exact callback type, independent of any textual classifier.
        expected = tuple("error" if v in ("communication", "deviceState") else v for v in truth(row))
        if expected != answers(trace):
            raise RuntimeError(f"call response changed at {condition}")
        if forwarded == "deliveryUncertain" and "uncertainDelivery" not in expected:
            mismatches[condition.split("-")[1]] += 1
        if label in ("variants", "boundaries"):
            details.append(dict(condition=condition, requested=case.get("requested", False),
                                gap=case.get("gap"), replies=list(expected), request=forwarded,
                                level=level if forwarded else None, transientCount=int(first is not None)))
    if sum(calls.values()) + counts["held"] != counts["withError"]:
        raise RuntimeError("inconsistent totals")
    return dict(runs=len(cases), counts=dict(counts), requests=dict(calls),
                uncertainCategoryWithGenericReply=dict(mismatches), details=details)


def evaluate():
    for path in (MANAGER, OPEN_APS, DEVICE, STATUS_VIEW):
        verify_disabled_source(path)
    groups = {"primary": primary(), "variants": list(variants()), "sequences": list(sequences()),
              "boundaries": list(boundaries())}
    if [len(c) for c in groups.values()] != [48, 20, 375, 6]:
        raise RuntimeError("H8 design changed")
    cases = [c for group in groups.values() for c in group]
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        programs = [run_cases(Path(tmp), cases, release, enabled, alert_code=adapter(release))
                    for release, enabled in ((True, False), (False, False), (False, True))]
    traces = [check_io(*args, i) for i, args in enumerate(zip(cases, *programs, strict=True), 1)]
    report = dict(reference=BASE, loopkit=LOOPKIT, pairedRuns=len(cases), executionDifferences=0)
    start = 0
    for label, inputs in groups.items():
        end = start + len(inputs)
        report[label] = assess(label, inputs, programs[0][start:end], traces[start:end])
        start = end
    report["totalRequests"] = sum(len(r["alerts"]["requests"]) for r in programs[0])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the Horizon report after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if measured != json.loads(REPORT.read_text()):
        raise RuntimeError("H8 differs from the checked-in report")
    print("H8:", measured["pairedRuns"], "paired runs,", measured["totalRequests"], "requests per build")
    for group in ("primary", "variants", "sequences", "boundaries"):
        print(group, {k: v for k, v in measured[group].items() if k != "details"})
