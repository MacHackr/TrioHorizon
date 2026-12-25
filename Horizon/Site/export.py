"""Compile the offline exhibit from the Swift projection and the versioned laboratory reports."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent.parent
REPORTS = SITE.parent / "Results"
BUILD = ROOT / "build/horizon"
OUT = ROOT / "docs/assets/data.js"
REFERENCE = "3491b2b12894cabc5701f9b036be00e25c685485"

sys.path.insert(0, str(SITE.parent / "Lab"))
sys.dont_write_bytecode = True
from extract import run_cases
from diagnostics import SUBSETS, examine
from matrix import primary as primary_cases, truth, view
from replay import normalized

# Only whole, finished examples are compared to an execution. Teaching steps have no timing model.
PAIRS = {
    "basal": "both/basal-uncertain",
    "bolus": "both/bolus-uncertain",
    "regular": "both/ok",
    "idle": "idle/ok",
    "paused": "both/suspended",
    "error": "both/bolus-error",
    "changed": "both/late-row",
}


def swift_examples():
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        binary = Path(tmp) / "showcase"
        core = sorted((ROOT / "Trio/Sources/Horizon/Core").glob("*.swift"))
        subprocess.run(["swiftc", "-DTRIO_HORIZON", "-parse-as-library", "-warnings-as-errors",
                        "-strict-concurrency=complete", "-swift-version", "6",
                        *core, SITE / "Exhibit.swift", "-o", binary], check=True)
        return json.loads(subprocess.check_output([binary]))


def report(key):
    data = json.loads((REPORTS / (key + ".json")).read_text())
    if data.get("reference", REFERENCE) != REFERENCE:
        raise ValueError(f"{key} uses a different reference")
    return data


def exhibit(h1, h2, h6):
    demo = swift_examples()
    raw = h1["primary"]["cases"] + h1["edges"]["cases"]
    originals = {row["case"]["name"]: row for row in raw}
    checks = {row["name"]: row for row in h2["h1"]["cases"]}
    demo["reference"] = {}
    for slug, suffix in PAIRS.items():
        name = f"closed/{suffix}/prior/60"
        current = demo["samples"][slug][-1]
        h, identity = originals[name], checks[name]
        if (current["states"] != h["truth"] or current["states"] != h["horizon"]
                or current["outcome"] != h["outcome"] or current["mark"] != identity["creationToMark"]
                or current["readToWrite"] != identity["readToMark"]):
            raise ValueError(f"mismatch between exhibit and replay for {name}")
        demo["reference"][slug] = dict(name=name, ring=h["ring"], visible=h["visibleRow"],
                                       age=h["loopAge"], failure=h["failure"])
    extra = {"gap": "incomplete", "pending": "inProgress", "separate": "returned"}
    if set(demo["samples"]) != set(PAIRS) | set(extra):
        raise ValueError("unclassified example")
    for key, state in extra.items():
        if demo["samples"][key][-1]["outcome"] != state:
            raise ValueError(f"unexpected {key} state")
    late = demo["samples"]["separate"][-1]
    if not late["separate"] or late["states"] != demo["samples"]["regular"][-1]["states"]:
        raise ValueError("separate message altered command responses")
    damaged = demo["samples"]["gap"][-1]
    if not damaged.get("caveat") or damaged["states"] != ["unknown", "unknown"]:
        raise ValueError("an unverified mention must be visible but cannot identify a command")
    waiting = next(r for r in h6["cases"]
                   if r["case"] == "closed/both/bolus-uncertain/prior/60" and r["cancelAt"] is None)
    stops = [f["states"] for f in demo["samples"]["pending"] if "pending" in f["states"]]
    if stops != waiting["beforeReply"]:
        raise ValueError("the waiting example no longer matches the delayed callbacks")
    return demo


def diagnostics(original, rows):
    """Rebuild the witnesses for any marker selection and check all H9 counters."""
    data = report("H9")
    if data["markerOrder"] != list(SUBSETS[-1]):
        raise ValueError("unexpected marker order")
    for run, row, evidence in zip(original, rows, data["H1"]["cases"], strict=True):
        if (row["name"] != evidence["name"] or run["markers"] != evidence["markers"]
                or row["truth"] != evidence["replies"] or
                any(evidence["groups"][k] != row["groups"][k] + 1 for k in ("status", "extended"))):
            raise ValueError("diagnostic report no longer agrees with release observations")
    result = {}
    for group in ("H1", "H5"):
        cases = data[group]["cases"]
        replies = [case["replies"] for case in cases]
        result[group] = dict(replies=replies)
        for layer, scores in data[group]["scores"].items():
            groups = [case["groups"][layer] for case in cases]
            result[group][layer] = {}
            for model, series in scores.items():
                options = []
                for mask, alphabet in enumerate(SUBSETS):
                    words = [tuple(m for m in r["markers"] if m in alphabet) for r in cases]
                    counts, witness = examine(groups, replies, words, alphabet, model)
                    if any(series[k][mask] != n for k, n in counts.items()):
                        raise ValueError(f"{group}/{layer}/{model}/{mask}: unexpected counts")
                    if mask == 15 and witness != series["allMarkersWitness"]:
                        raise ValueError("incorrect counterexample for the full selection")
                    options.append(dict(correct=counts["guaranteed"], complete=counts["complete"], pair=witness))
                result[group][layer][model] = options
    return result


def omissions(rows):
    """Case 24. Preserve the negative control when both observation sites lose the same step."""
    earlier = report("H10-before")["H1"]
    current = report("H10")["H1"]
    row = rows[23]
    key = row["truth"]
    if row["name"] != "closed/both/bolus-uncertain/first/60" or key != ["returned", "uncertainDelivery"]:
        raise ValueError("unexpected loss example")
    for data in (earlier, current):
        if data["complete"]["counts"]["correct"] != 96:
            raise ValueError("complete controls no longer match the reference")
    disturbed = current["omissions"]["counts"]
    if (disturbed["unknown"] != disturbed["questions"] or
            disturbed["incomingUncertainty"] != disturbed["unverifiedWarnings"]):
        raise ValueError("cannot infer that every disrupted example withholds both responses")

    def recorded(series, lost):
        matches = [r for r in series["wrong"] if r["name"] == row["name"] and r["omit"] == lost]
        if len(matches) != 1 or matches[0]["expected"] != key:
            raise ValueError("missing counterexample")
        return matches[0]["received"]

    first = ["basal.calling", "basal.returned"]
    skipped = recorded(earlier["omissions"], first)
    crossed = recorded(earlier["omissions"], ["basal.returned", "bolus.calling"])
    combined = recorded(current["sharedLoss"], ["basal.branch", *first])
    open_pair = ["unknown", "unknown"]
    return dict(control=[key, key], transition=[crossed, open_pair],
                first=[skipped, open_pair], shared=[skipped, combined])


def possibilities():
    """Reconstruct H11's support sets with the two versions of the failure model."""
    from partial import run_rules
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        _, model = run_rules(Path(tmp))
    if model != report("H11")["model"]:
        raise ValueError("review H11 possibilities")
    return {entry["observed"]: {k: entry.get(k, []) for k in ("E", "W")} for entry in model["words"]}


def callbacks():
    before, after = report("H11"), report("H12")
    values = {}
    for label in ("H1", "H5"):
        previous = before[label]["groups"]["hiddenCall"]["H10"]
        rows = {k: row for k, row in after[label]["groups"].items() if k != "before"}
        if rows["hiddenCall"]["runs"] != previous["runs"]:
            raise ValueError("the two observer versions are not comparable")
        # H11 counted any incorrect claim that a call was absent separately.
        # Check its remaining wrong answers against the explicit counterexamples.
        if any(answer not in (None, actual, "error", "uncertainDelivery", "notCalled")
               for example in before[label]["examples"]
               for answer, actual in zip(example["H10"], example["actual"], strict=True)):
            raise ValueError("unexpected claim of a successful return in H11")
        rows["previous"] = dict(previous, wrongErrorSite=previous["wrong"] - previous["falseNotCalled"])
        for stats in rows.values():
            if (stats["correct"] + stats["wrong"] + stats["unknown"] != stats["questions"]
                    or stats["wrong"] != stats["falseNotCalled"] + stats["wrongErrorSite"]):
                raise ValueError("unexpected H12 outcome")
        values[label] = rows
    return values


def notifications():
    measured = report("H13")
    pairs = measured["pairs"]
    keys = {(r["first"], r["same"], r["action"], r["seconds"]) for r in pairs}
    totals = measured["perProgram"]["pair"]
    if (len(pairs) != 160 or len(keys) != 160 or totals["issue"] != 320
            or sum(r["adds"] for r in pairs) != totals["add"]
            or sum(r["warnings"] for r in pairs) != totals["warning"]
            or sum(r["secondHeld"] for r in pairs) != 36
            or any(r["adds"] != 2 - int(r["secondHeld"]) for r in pairs)):
        raise ValueError("review H13 before presenting the notification counts")
    return pairs


def missing_evidence(demo, rows):
    """Keep earlier false exclusions, deliberate corruption and dropped endings distinct."""
    h14, before, h15, h16 = map(report, ("H14", "H15-before", "H15", "H16"))
    if (rows[47]["name"] != demo["reference"]["bolus"]["name"]
            or demo["endings"]["intact"] != demo["samples"]["bolus"][-1]):
        raise ValueError("the illustration is based on H1 case 48")
    expected = {"intact": ("driverFailed", rows[47]["truth"]),
                "report": ("driverFailed", rows[47]["truth"]),
                "exit": ("incomplete", ["unknown", "unknown"]),
                "both": ("inProgress", ["returned", "pending"])}
    for key, (outcome, states) in expected.items():
        frame = demo["endings"][key]
        if (frame["outcome"] != outcome or frame["states"] != states
                or frame["mark"] != ("same" if key == "intact" else "pending")
                or bool(frame.get("caveat")) != (key != "both")):
            raise ValueError("unexpected Swift ending in " + key)

    branches = {}
    for label, size, hints in (("H1", 48, 8), ("H5", 70, 21)):
        groups = h14[label]["groups"]
        hidden = groups["hiddenCall"]
        if (hidden["runs"] != report("H12")[label]["groups"]["hiddenCall"]["runs"]
                or hidden["unknown"] != hidden["questions"] or hidden["wrong"]
                or groups["falseSkip"]["wrong"] != groups["falseSkip"]["falseNotCalled"]):
            raise ValueError("review the H14 comparison")
        branches[label] = dict(hidden=hidden, corrupt=groups["falseSkip"])
        initial, previous, current = [version[label]["groups"]["first"]
                                      for version in (before, h15, h16["repeated"])]
        if (initial["runs"] != previous["runs"] or current["runs"] != previous["runs"]
                or current["unknown"] != current["questions"] or previous["unknown"] != previous["questions"]
                or not initial["wrongRuns"] or not previous["uncertainty"]["lost"]
                or previous["uncertainty"]["lost"] != current["uncertainty"]["unassigned"]):
            raise ValueError("review the H15 comparison")
        for key in expected:
            entry = h16["controls"][label][key]
            if (entry["runs"] != size or entry["questions"] != size * 2 or entry["wrong"]
                    or entry["correct"] + entry["unknown"] != entry["questions"]):
                raise ValueError("review the H16 trial counts")
            for name in ("previousUncertainty", "uncertainty"):
                kind = "right" if key in ("intact", "report") else (
                    "unassigned" if key == "exit" and name == "uncertainty" else "lost")
                if sum(entry[name].values()) != hints or entry[name][kind] != hints:
                    raise ValueError("review the H16 uncertainty categories")
    return dict(branches=branches, controls=h16["controls"])


def ring_pairs():
    before = report("H17-before")["locales"]
    after = report("H17")["locales"]
    expected = {(cause, running) for cause in ("boundary", "highlight", "missing") for running in (True, False)}
    selections = {}
    for locale in ("de_DE", "en_US"):
        rows = []
        for old, new in zip(before[locale]["pairs"], after[locale]["pairs"], strict=True):
            if (old["left"] != new["left"] or old["left"]["label"] != old["right"]["label"]
                    or new["left"]["label"] == new["right"]["label"]
                    or old["left"]["color"] != "loopGreen" or old["right"]["color"] != "loopRed"
                    or old["pump"] != 20 or old["identical"] == new["identical"]
                    or any(old[k] != new[k] for k in ("running", "cause", "glucoseBefore", "glucoseAfter", "pump"))
                    or new["right"]["color"] != "loopRed" or not new["right"]["issue"]):
                raise ValueError(f"review H17 pair in {locale}")
            common, changed = old["left"]["label"].split(", "), new["right"]["label"].split(", ")
            if len(changed) != len(common) + 1 or common != changed[:2] + changed[3:]:
                raise ValueError("the H17 highlight must be the only addition")
            rows.append(dict(cause=old["cause"], running=old["running"], first=old["glucoseBefore"],
                             second=old["glucoseAfter"], pump=old["pump"],
                             common=old["left"]["label"], changed=new["right"]["label"], notice=changed[2]))
        if (len(rows) != len(expected) or {(r["cause"], r["running"]) for r in rows} != expected
                or before[locale]["oneBit"] != after[locale]["label"] or after[locale]["label"]["ambiguous"]):
            raise ValueError("review H17 selections")
        selections[locale] = rows
    return selections


def status_times(demo, rows):
    history = report("H18")
    if (history["primaryElapsed"], history["inclusiveEnd"], history["clock"], history["timeZone"]) != (
            60, 660, 1_800_000_000, "Europe/Berlin"):
        raise ValueError("review the H18 time axis")
    de = history["locales"]["de_DE"]
    by_name = {}
    for row, test, view in zip(rows, history["cases"], de["primary"], strict=True):
        if (row["name"] != test["name"] or row["truth"] != test["calls"] or view["color"] != test["ring"]):
            raise ValueError("review the H1 and H18 case mapping")
        by_name[row["name"]] = (test, view)
    for key, reference in demo["reference"].items():
        if key == "changed":  # An H1 edge case, outside the 48 main cases in H18.
            continue
        test, view = by_name[reference["name"]]
        if (test["last"], test["visible"], test["error"], view["color"]) != (
                reference["age"], reference["visible"], reference["failure"], reference["ring"]):
            raise ValueError("the demo endpoint differs from H18")
        reference["ringLabel"] = view["label"]
        reference["title"] = view["sheet"]["title"]
    paths = {}
    for number, path in de["paths"].items():
        case = history["cases"][int(number) - 1]
        changes = []
        at = 0
        for segment in path["intervals"]:
            value = segment["view"]
            if segment["start"] != at or segment["end"] < at or value["sheet"]["badge"] != value["color"]:
                raise ValueError("review time segments and colors")
            changes.append(dict(at=at, color=value["color"], title=value["sheet"]["title"], label=value["label"]))
            at = segment["end"] + 1
        if at != 661 or case["number"] != int(number):
            raise ValueError("incomplete H18 timeline")
        paths[number] = dict(changes=changes, error=case["error"], calls=case["calls"], visible=case["visible"])
    if sorted(map(int, paths)) != [17, 18, 22, 24, 41, 42, 46, 48]:
        raise ValueError("review time series selection")
    return paths


def error_times():
    original, updated = report("H19-before"), report("H19")
    for key in ("clock", "timeZone", "loopkit", "kinds"):
        if original[key] != updated[key]:
            raise ValueError(f"review H19 {key}")
    if original["clock"] != 1_800_000_000 or original["timeZone"] != "Europe/Berlin":
        raise ValueError("review H19 clock")
    old, new = (v["locales"]["de_DE"] for v in (original, updated))
    if (new["changed"] != old["loopHeadings"] or old["loopHeadings"] != dict(loop=60, driver=60, manual=60)
            or new["detailsPreserved"] != 180 or new["sourcesStillAmbiguous"] != 60
            or old["differentMinute"] != 120 or old["changedAtOneSecond"] != 15
            or old["examples"]["manual"] != old["examples"]["driver"]):
        raise ValueError("review the H19 explanations")
    times = []
    for before, after in zip(old["times"], new["times"], strict=True):
        if (before["sent"], before["delay"], before["samples"]) != (after["sent"], after["delay"], 15):
            raise ValueError("review the H19 time pairs")
        times.append(dict(sent=before["sent"], delay=before["delay"], same=before["sameMinute"],
                          original=before["heading"], updated=after["heading"]))
    if [(v["sent"], v["delay"]) for v in times] != [(s, d) for s in (0, 59) for d in (0, 1, 59, 60, 61, 300)]:
        raise ValueError("review the H19 grid")
    return dict(times=times, details=old["examples"])


def payload():
    h1, h2, h3a, h3b, h4, h5 = (report(k) for k in ("H1", "H2", "H3a", "H3b", "H4", "H5"))
    h6, h7, h8 = (report(k) for k in ("H6", "H7", "H8"))
    primary = h1["primary"]["scores"].copy()
    primary["extendedWithLog"] = h3a["ablation"]["primary"]["extendedExistingBasalLog"]
    if any(v["questions"] != 96 for v in primary.values()) or primary["extendedWithLog"]["correct"] != 96:
        raise ValueError("the subset display requires verified answers for all 96 log comparisons")
    rows = []
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        original = run_cases(Path(tmp), primary_cases())
    classes = {key: {} for key in ("status", "extended", "extendedWithLog")}
    for row, run, test in zip(h1["primary"]["cases"], original, primary_cases(), strict=True):
        case = row["case"]
        if case != test or list(normalized(truth(run))) != row["truth"]:
            raise ValueError(f"release differs for {case['name']}")
        membership = {}
        for key, index in classes.items():
            # Compare actual observed features. Matching answer counts would be insufficient.
            identity = (view(case, run, key != "status"), run["basalLog"] if key == "extendedWithLog" else None)
            membership[key] = index.setdefault(identity, len(index))
        rows.append(dict(name=case["name"], mode=case["mode"], prior=case["prior"], plan=case["plan"],
                         condition=case["condition"], truth=row["truth"], status=row["status"],
                         extended=row["extended"], horizon=row["horizon"], groups=membership))
    for row in rows:
        for key in classes:
            peers = [r for r in rows if r["groups"][key] == row["groups"][key]]
            outcomes = [set(peer["truth"][i] for peer in peers) for i in range(2)]
            inferred = [next(iter(v)) if len(v) == 1 else None for v in outcomes]
            if inferred != row.get(key, row["truth"]):
                raise ValueError(f"equivalence class disagrees with {key} for {row['name']}")
            row[key] = inferred
    demo = exhibit(h1, h2, h6)
    times = status_times(demo, rows)
    return dict(
        reference=REFERENCE, demo=demo, cases=rows, primary=primary, times=times, errors=error_times(),
        waits=h6["counts"], alerts=h8["variants"]["details"],
        diagnostics=diagnostics(original, rows), omissions=omissions(rows), possibilities=possibilities(),
        callbacks=callbacks(), notifications=notifications(), loss=missing_evidence(demo, rows), rings=ring_pairs(),
        backlog=[row for row in h7["bursts"] if row["workload"] == "mixed"],
        connected=h5["noPriorScores"], recovery=h3a["recovery"], damaged=h3b,
        storage=dict(original=h2["h1"]["rows"], additional=h2["extra"]["rows"]),
        logLoss=h3a["ablation"]["omitOneActualLog"], signals=h4["comparison"],
        counts=dict(paired=h1["pairedRuns"], late=h2["pairedRuns"], repeated=h3a["pairedRuns"],
                    connected=h5["pairedRuns"], calls=h5["argumentChecks"]),
    )


def render():
    BUILD.mkdir(parents=True, exist_ok=True)
    data = json.dumps(payload(), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "// Generated by Horizon/Site/export.py from synthetic cases only.\nwindow.HorizonData=" + data + ";\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the offline data bundle")
    args = parser.parse_args()
    rendered = render()
    if args.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(rendered)
    if not OUT.exists() or OUT.read_text() != rendered:
        raise SystemExit("Exhibit data is stale. Review the lab reports and regenerate the site data.")
    print("Verified 10 Swift sequences, 7 compared endpoints, 2 delayed calls, 48 primary runs, "
          "384 H9 selections, 192 H11 patterns, 160 H13 pairs, H14/H15 comparisons, 4 H16 endings, "
          "12 H17 pairs, 8 H18 time courses and 12 H19 time pairs.")
