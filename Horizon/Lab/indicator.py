"""H17. Compare the color and the accessibility string of the released loop indicator."""
import argparse
from collections import Counter, defaultdict
from itertools import product
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from extract import APP, RING, between, member
from frosty import BASE, BUILD, LAB, ROOT, source
from replay import STATUS_VIEW, verify_disabled_source

HOME = "Trio/Sources/Modules/Home/HomeStateModel.swift"
PANEL = "Trio/Sources/Modules/Home/View/MultiUsePanelState.swift"
MODE = "Trio/Sources/Models/DosingMode.swift"
FORMAT = "Trio/Sources/Helpers/Formatters.swift"
STRINGS = "Trio/Sources/Localizations/Main/Localizable.xcstrings"
LOCALES = ("de_DE", "en_US")
KEYS = ("Closed Loop", "Open Loop", "Low Glucose Suspend", "Basal Testing",
        "manual temporary basal running", "not dosing", "not looping", "looping normally",
        "last loop delayed", "loop overdue", "in progress", "last device communication %@",
        "last loop %@", "less than a minute", "less than a minute ago", "%@ ago")
BEFORE = LAB.parent / "Results/H17-before.json"
REPORT = LAB.parent / "Results/H17.json"


def assemble(release):
    def read(rel):
        return source(rel) if release else (ROOT / rel).read_text()

    view, home, panel, fmt, mode = map(read, (RING, HOME, PANEL, FORMAT, MODE))
    sheet = read(STATUS_VIEW)
    if view.count(".accessibilityLabel(Text(loopAccessibilityLabel))") != 2:
        raise ValueError("review the two accessibility label sites")
    fields = {
        "config": member(view, "fileprivate enum Config"),
        "fields": between(view, "    let dosingMode:", "    /// Fraction of the ring"),
        "ring": member(view, "static func ringColor("),
        "lastDate": member(view, "private var lastDeviceDate:"),
        "caption": member(view, "private var timeString:"),
        "color": member(view, "private var color:"),
        "label": member(view, "private var loopAccessibilityLabel:"),
        "mode": between(mode, "enum AutomationLevel", "    var miniHint:") + "\n}",
        "limit": between(panel, "static let cgmStaleAfter:", "\n"),
        "dates": between(home, "var lastGlucoseDate:", "        /// A device has stopped reporting"),
        "issue": between(home, "var hasDeviceIssue: Bool", "\n        }\n") + "\n        }",
        "duration": between(fmt, "    enum SpanStyle", "\n}\n\nextension Date"),
        "elapsed": member(fmt, "func formattedTimeAgo("),
        "spoken": member(fmt, "func formattedSpokenTimeAgo("),
        "timeOfDay": between(fmt, "static var timeOfDay: Self", "\n"),
        "badge": member(sheet, "private var statusBadgeColor:"),
        "title": member(sheet, "private func title(forDeliverAt"),
        "update": member(sheet, "private func setStatusTitle()"),
    }
    template = (LAB / "Indicator.swift.in").read_text()
    for name, body in fields.items():
        marker = "// LAB:" + name
        if template.count(marker) != 1:
            raise ValueError("missing insertion point " + name)
        body = re.sub(r"\blocalized:", "releaseText:", body)
        body = body.replace("timeIntervalSinceNow", "timeIntervalSince(TestClock.now)")
        body = body.replace("Date()", "TestClock.now")
        body = body.replace("formatted(.timeOfDay)", "formatted(.timeOfDay.locale(TestClock.locale))")
        body = body.replace("Locale = .autoupdatingCurrent", "Locale = TestClock.locale")
        template = template.replace(marker, body)
    if "// LAB:" in template:
        raise ValueError("unfilled insertion point")
    return template


def compile_program(directory, release, enabled):
    name = "Release" if release else ("Horizon" if enabled else "Disabled")
    program, binary = directory / (name + ".swift"), directory / name
    program.write_text(assemble(release))
    flags = ["-DTRIO_HORIZON"] if enabled else []
    sources = [] if release else sorted((APP / "Core").glob("*.swift"))
    subprocess.run(["swiftc", "-parse-as-library", "-swift-version", "5", "-warnings-as-errors",
                    *flags, *sources, program, "-o", binary], check=True)
    return binary


def translations(extra=()):
    strings = json.loads(source(STRINGS))["strings"]
    result = {"de_DE": {}, "en_US": {}}
    for key in (*KEYS, *extra):
        unit = strings[key]["localizations"]["de"]["stringUnit"]
        if unit["state"] != "translated" or any(unit["value"].count(token) != key.count(token)
                                                 for token in ("%@", "%lld")):
            raise ValueError("review catalog entry " + key)
        result["de_DE"][key] = unit["value"]
        result["en_US"][key] = key
    return result


def compare(binary, locale, strings, cases):
    batch = {"cases": cases, "locale": locale, "strings": strings}
    rows = json.loads(subprocess.check_output([binary], input=json.dumps(batch).encode(), timeout=120,
                                              env={**os.environ, "TZ": "Europe/Berlin"}))
    if len(cases) != len(rows):
        raise ValueError("incomplete indicator comparison")
    return rows


def grid():
    modes = ("closed", "open", "lowGlucoseSuspend", "basalTesting")
    glucose = (None, -1, 0, 20, 59, 60, 719, 720, 721, 1800)
    pump = (None, 20, 720, 721)
    last = (None, 60, 330, 331, 630, 631, 86400, 86401)
    bits = (False, True)
    fields = ("mode", "manual", "running", "highlight", "glucose", "pump", "last")
    rows = [dict(zip(fields, vector, strict=True))
            for vector in product(modes, bits, bits, bits, glucose, pump, last)]
    if len(rows) != 10240 or len({tuple(row.values()) for row in rows}) != len(rows):
        raise ValueError("review H17 matrix")
    return rows

def expected(test):
    """Independent decision table for the grid. A manual basal has precedence."""
    missing = test["glucose"] is None or test["glucose"] > 720
    issue = test["highlight"] or missing
    age = test["last"]
    if test["manual"]:
        color = "loopManualTemp"
    elif test["mode"] == "open":
        color = "loopRed" if issue else "loopGreen"
    elif age is None:
        color = "secondary"
    elif age > 630:
        color = "loopRed"
    elif age > 330:
        color = "loopYellow"
    else:
        color = "loopGreen"
    return issue, color


def examined(test):
    return test["mode"] == "open" and not test["manual"]


def profile(cases, rows, key):
    groups = defaultdict(Counter)
    for case, row in zip(cases, rows, strict=True):
        if examined(case):
            groups[key(case, row)][row["color"]] += 1
    total = sum(g.total() for g in groups.values())
    mixed = [g for g in groups.values() if len(g) > 1]
    ambiguous = sum(g.total() for g in mixed)
    return dict(cases=total, groups=len(groups), mixedGroups=len(mixed), ambiguous=ambiguous,
                determined=total - ambiguous)


def pairs(cases, rows):
    index = {(c["running"], c["glucose"], c["highlight"]): r
             for c, r in zip(cases, rows, strict=True) if examined(c) and c["last"] is None and c["pump"] == 20}
    results = []
    for running in (False, True):
        for cause, a, b in (("highlight", 59, 59), ("boundary", 720, 721), ("missing", 720, None)):
            left = index[running, a, False]
            right = index[running, b, cause == "highlight"]
            if left["color"] != "loopGreen" or right["color"] != "loopRed":
                raise ValueError(f"unmatched color pair for {cause}")
            results.append(dict(cause=cause, running=running, glucoseBefore=a, glucoseAfter=b, pump=20,
                                left=left, right=right, identical=left["label"] == right["label"]))
    return results


def describe(cases, rows):
    colors = Counter()
    for test, row in zip(cases, rows, strict=True):
        if (row["issue"], row["color"]) != expected(test) or not row["label"]:
            raise ValueError(f"indicator check failed for {test} -> {row}")
        colors[row["color"]] += 1
    comparisons = pairs(cases, rows)
    return dict(
        cases=len(rows), colors=dict(colors), pairs=comparisons,
        indistinguishable=sum(r["identical"] for r in comparisons),
        label=profile(cases, rows, lambda c, r: r["label"]),
        exactContacts=profile(cases, rows, lambda c, r: (r["label"], c["glucose"], c["pump"])),
        oneBit=profile(cases, rows, lambda c, r: (r["label"], r["issue"])),
    )


def verify_change(cases, original, current, strings, locale):
    phrase = {"de_DE": "Hinweis zu Pumpe oder Glukosedaten", "en_US": "pump or glucose data notice"}[locale]
    changed = 0
    for case, before, now in zip(cases, original, current, strict=True):
        desired = dict(before)
        if examined(case) and expected(case)[0]:
            base = strings["not dosing"]
            if before["label"].count(base) != 1:
                raise ValueError("review the open-loop status")
            desired["label"] = before["label"].replace(base, base + ", " + phrase)
            changed += 1
        if now != desired:
            raise ValueError(f"unintended difference at {case}: {before} -> {now}")
    return changed


def evaluate():
    for path in (RING, HOME, MODE, PANEL, FORMAT, STRINGS, STATUS_VIEW):
        verify_disabled_source(path)
    cases = grid()
    strings = translations()
    before, after = {}, {}
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        programs = [compile_program(Path(tmp), release, enabled)
                    for release, enabled in ((True, False), (False, False), (False, True))]
        for locale in LOCALES:
            original, disabled, current = [compare(binary, locale, strings[locale], cases) for binary in programs]
            if original != disabled:
                raise ValueError("disabled build changed")
            before[locale] = describe(cases, original)
            changed = verify_change(cases, original, current, strings[locale], locale)
            report = describe(cases, current)
            if (report["indistinguishable"] or report["label"]["ambiguous"]
                    or report["label"] != before[locale]["oneBit"]):
                raise ValueError("the selected ring state is not uniquely represented")
            after[locale] = dict(report, changed=changed, unchanged=len(cases) - changed)
    if json.loads(BEFORE.read_text()) != dict(reference=BASE, locales=before):
        raise ValueError("release differs from H17-before")
    return dict(reference=BASE, locales=after)


def save_or_check(path, report, write):
    if write:
        path.write_text(json.dumps(report, sort_keys=True, ensure_ascii=False, indent=2) + "\n")
    if json.loads(path.read_text()) != report:
        raise ValueError(f"{path.name} changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    BUILD.mkdir(parents=True, exist_ok=True)
    result = evaluate()
    for language, measurement in result["locales"].items():
        print(language, measurement["cases"], measurement["changed"], "changed labels,",
              measurement["indistinguishable"], "indistinguishable pairs")
        for key in ("label", "exactContacts", "oneBit"):
            print(key, measurement[key])
    save_or_check(REPORT, result, args.write)
