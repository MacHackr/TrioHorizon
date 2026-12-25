"""H18. Feed matched H1 endpoints to the actual functions for two independent times."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo

from frosty import BASE, BUILD, LAB
import indicator
from matrix import primary, truth
import replay

REPORT = LAB.parent / "Results/H18.json"
TITLE_KEYS = ("Determined at %@", "Enacted at %@", "Trio has not looped in %lld minutes.",
              "Trio has not run in %lld minutes.", "No recent determination.", "Not looping.")
WINDOW = range(661)
EXAMPLES = ("ok", "suspended", "basal-uncertain", "bolus-uncertain")
END = 1_800_000_000  # Boundary.swift.in and Indicator.swift.in
ZONE = "Europe/Berlin"


def shift(age, seconds):
    return None if age is None else age + seconds


def snapshot(case, result, elapsed):
    shown = result.get("shown")
    if shown and not (shown["enacted"] and shown["reported"]):
        raise ValueError("the primary demonstration assumes marked rows")
    age = result.get("loopAge")
    if age is not None and age - case["elapsed"] not in (0, 240):
        raise ValueError("review observed success times")
    if shown and shown["ageAtEnd"] != {"new": 1, "old": 240}[shown["key"]]:
        raise ValueError("review observed row time")
    return dict(mode=case["mode"], manual=case["condition"] == "manual", running=False,
                highlight=False, glucose=20, pump=20, elapsed=elapsed,
                last=shift(age, elapsed - case["elapsed"]),
                selectedAge=None if not shown else shown["ageAtEnd"] + elapsed)


def expected_title(row, language, strings):
    """The title uses plan age, not completion time. Python round ties differ from Swift."""
    age = row["selectedAge"]
    automatic = row["mode"] != "open"
    if age is None:
        return strings["Not looping." if automatic else "No recent determination."]
    if age > 300:
        key = "Trio has not looped in %lld minutes." if automatic else "Trio has not run in %lld minutes."
        return strings[key].replace("%lld", str((age + 30) // 60))
    when = datetime.fromtimestamp(END + row["elapsed"] - age, ZoneInfo(ZONE))
    displayed = when.strftime("%H:%M") if language == "de_DE" else when.strftime("%I:%M %p").lstrip("0")
    return strings["Enacted at %@" if automatic else "Determined at %@"].replace("%@", displayed)


def validate(row, output, language, strings):
    # The badge does not have the manual priority of the outer ring.
    auto = row["mode"] != "open"
    if not auto:
        badge = "loopGreen"
    elif row["selectedAge"] is None:
        badge = "secondary"
    elif row["last"] is None or row["last"] > 630:
        badge = "loopRed"
    elif row["last"] > 330:
        badge = "loopYellow"
    else:
        badge = "loopGreen"
    ring = "loopManualTemp" if row["manual"] else badge
    if output["color"] != ring or output["sheet"]["badge"] != badge or output["issue"]:
        raise ValueError(f"unexplained ring or badge at {row}: {output}")
    if output["sheet"]["title"].split() != expected_title(row, language, strings).split():
        raise ValueError(f"unexpected title at {row}: {output}")
    normal = strings["looping normally"] in output["label"]
    if normal != (auto and ring == "loopGreen"):
        raise ValueError(f"unexpected wording at {row}: {output}")
    return normal


def observations():
    cases = primary()
    rows, records = replay.paired(cases)
    h1 = json.loads((LAB.parent / "Results/H1.json").read_text())
    review = json.loads(json.dumps(replay.analyze(cases, rows, records)))
    if h1["reference"] != BASE or h1["primary"] != review:
        raise ValueError("H1 comparison failed before examining time")
    points, intervals, labels = [], {}, []
    for i, (case, run, record) in enumerate(zip(cases, rows, records, strict=True), 1):
        p = snapshot(case, run, case["elapsed"])
        points.append(p)
        calls = replay.normalized(truth(run))
        if replay.answers(record) != calls:
            raise ValueError("observed result changed")
        labels.append(dict(number=i, name=case["name"], prior=case["prior"], ring=run["ring"],
                           visible=(run.get("shown") or {}).get("key"), last=p["last"], selectedAge=p["selectedAge"],
                           calls=list(calls), outcome=record["outcome"], error="error" in run))
        if case["mode"] == "closed" and case["plan"] == "both" and case["condition"] in EXAMPLES:
            intervals[i] = [snapshot(case, run, t) for t in WINDOW]
    if len(points) != 48 or len(intervals) != 8:
        raise ValueError("incomplete inputs")
    return points, intervals, labels


def compress(presentations):
    """Coalesce adjacent identical outputs only. These are inclusive integer sample positions."""
    groups = []
    for t, value in enumerate(presentations):
        if groups and groups[-1]["view"] == value:
            groups[-1]["end"] = t
        else:
            groups.append(dict(start=t, end=t, view=value))
    expanded = [group["view"] for group in groups for _ in range(group["start"], group["end"] + 1)]
    if expanded != presentations:
        raise ValueError("presentation changes lost")
    return groups

def summarize(points, intervals, labels, language, strings, readings):
    initial = []
    for case, p, view in zip(labels, points, readings[:len(points)], strict=True):
        normal = validate(p, view, language, strings)
        if view["color"] != case["ring"]:
            raise ValueError(f"release ring mismatch for {case['number']}")
        initial.append(dict(view, normal=normal))
    errors = [c["number"] for c in labels if {"error", "uncertainDelivery"}.intersection(c["calls"])]
    if not all(labels[n - 1]["error"] for n in errors):
        raise ValueError("the separate error observation must be preserved")
    counts = {}
    for prior in (False, True):
        group = [n for n in errors if labels[n - 1]["prior"] == prior]
        uncertain = [n for n in group if "uncertainDelivery" in labels[n - 1]["calls"]]
        counts["withPrior" if prior else "withoutPrior"] = dict(
            errors=len(group), normal=sum(initial[n - 1]["normal"] for n in group),
            uncertain=len(uncertain), normalUncertain=sum(initial[n - 1]["normal"] for n in uncertain),
            olderRow=sum(labels[n - 1]["visible"] == "old" for n in group),
        )
    paths = {}
    start = len(points)
    for n, states in intervals.items():
        timeline = readings[start:start + len(states)]
        start += len(states)
        if timeline[60] != readings[n - 1] or points[n - 1] != states[60]:
            raise ValueError(f"time series differs from H1 endpoint at {n}")
        overlap = []
        for t, (state, output) in enumerate(zip(states, timeline, strict=True)):
            if (validate(state, output, language, strings) and state["selectedAge"] is not None
                    and state["selectedAge"] > 300):
                overlap.append(t)
        if overlap and overlap != list(range(overlap[0], overlap[-1] + 1)):
            raise ValueError("more than one overlap interval")
        paths[str(n)] = dict(intervals=compress(timeline), overlapSamples=len(overlap),
                             overlap=[overlap[0], overlap[-1]] if overlap else [])
    if start != len(readings):
        raise ValueError("unexpected additional observations")
    for first, second in [(22, 24), (46, 48)]:
        if (labels[first - 1]["calls"] == labels[second - 1]["calls"]
                or paths[str(first)] != paths[str(second)]):
            raise ValueError("review the two uncertainty paths")
    return dict(driverErrors=counts, primary=initial, paths=paths)


def evaluate():
    points, intervals, labels = observations()
    inputs = points + [row for rows in intervals.values() for row in rows]
    catalogs = indicator.translations(TITLE_KEYS)
    results = {}
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        programs = [indicator.compile_program(Path(tmp), release, enabled)
                    for release, enabled in ((True, False), (False, False), (False, True))]
        for language in indicator.LOCALES:
            strings = catalogs[language]
            actual, disabled, active = [indicator.compare(binary, language, strings, inputs) for binary in programs]
            if actual != disabled or active != actual:
                raise ValueError("ring or title changed between builds")
            results[language] = summarize(points, intervals, labels, language, strings, actual)
    a, b = results.values()
    if a["driverErrors"] != b["driverErrors"] or any(
            a["paths"][k]["overlap"] != b["paths"][k]["overlap"] for k in a["paths"]):
        raise ValueError("review language differences")
    return dict(reference=BASE, clock=END, timeZone=ZONE, primaryElapsed=60, inclusiveEnd=WINDOW.stop - 1,
                perProgramPerLanguage=len(inputs), cases=labels, locales=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = evaluate()
    print("H18:", result["perProgramPerLanguage"], "presentations per build and language")
    for lang, measurement in result["locales"].items():
        print(lang, measurement["driverErrors"])
        print("overlaps", {k: v["overlap"] for k, v in measurement["paths"].items()})
    indicator.save_or_check(REPORT, result, args.write)
