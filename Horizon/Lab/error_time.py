"""H19. Source and clock of the red error heading at the lastError boundary."""
import argparse
from datetime import datetime
import itertools
import json
from pathlib import Path
import subprocess
import tempfile
from zoneinfo import ZoneInfo

from extract import APP, MANAGER, between, member
from frosty import BASE, BUILD, LAB, ROOT, git, source
from indicator import FORMAT, HOME, LOCALES, compare, translations
from replay import DEVICE, STATUS_VIEW, verify_disabled_source
from signals import ERRORS, LOOPKIT
from status_time import END, ZONE

BEFORE = LAB.parent / "Results/H19-before.json"
REPORT = LAB.parent / "Results/H19.json"
SOURCES = ("loop", "driver", "manual")
SENT = (0, 59)
DELAYS = (0, 1, 59, 60, 61, 300)
ORIGINAL = "Loop at %@ failed."
WRAPPER = "Pump Error (%@)."
TYPES = dict(zip(ERRORS[:-1], ("Invalid Configuration", "Connection Failure", "Communication Failure",
                               "Device Refused"), strict=True))
PREFIX = {"de_DE": "Fehler · im Status erfasst um ", "en_US": "Error · added to status at "}


def strings():
    result = translations((ORIGINAL, WRAPPER))
    catalog = json.loads(git("-C", "LoopKit", "show",
                             f"{LOOPKIT}:LoopKit/Resources/Localizable.xcstrings"))["strings"]
    for key in TYPES.values():
        unit = catalog[key]["localizations"]["de"]["stringUnit"]
        if unit["state"] != "translated":
            raise ValueError(f"review driver translation for {key}")
        result["de_DE"][key] = unit["value"]
        result["en_US"][key] = key
    return result


def line(text, prefix):
    value, = [s.strip() for s in text.splitlines() if s.strip().startswith(prefix)]
    return value


def assemble(release):
    def read(rel):
        return source(rel) if release else (ROOT / rel).read_text()

    if git("rev-parse", f"{BASE}:LoopKit").strip() != LOOPKIT:
        raise ValueError("review the LoopKit pin")
    aps, device, home, sheet = map(read, (MANAGER, DEVICE, HOME, STATUS_VIEW))
    finish = member(aps, "private func finalizeLoop(")
    failed = between(aps, "} catch let bolusError {", "            issueAlertForCategory(")
    if "if let error = error {" not in finish or "lastError.send(nil)" not in finish.split("} else {")[-1]:
        raise ValueError("review loop finalization")
    route = between(aps, "        deviceDataManager.errorSubject", "            .store(in: &lifetime)")
    subscriber = between(home, "            apsManager.lastError", "                .store(in: &lifetime)")
    if (".receive(on: DispatchQueue.main)" not in subscriber or
            r".weakAssign(to: \.errorMessage, on: self)" not in subscriber):
        raise ValueError("review error subscriber")
    transform = between(subscriber, ".map {", "                .weakAssign(").removeprefix(".map ")
    group = between(sheet, "if let errorMessage = state.errorMessage,", "\n                }\n") + "\n                }"
    group = group.replace("Group {", "return Group {").replace('Text("Loop at ', 'Text(catalog: "Loop at ')
    group = group.replace("formatted(.timeOfDay)", "formatted(.timeOfDay.locale(TestClock.locale))")
    fields = {
        "clockAndLookup": between((LAB / "Indicator.swift.in").read_text(), "private enum TestClock", "protocol JSON"),
        "loopkit": git("-C", "LoopKit", "show", f"{LOOPKIT}:LoopKit/DeviceManager/PumpManagerError.swift"),
        "apsError": between(aps, "enum APSError: LocalizedError",
                            "// MARK: - Thread-safe loop serialization").replace("String(localized:", "String(releaseText:"),
        "timeOfDay": line(read(FORMAT), "static var timeOfDay:"),
        "publish": line(member(aps, "private func processError("), "lastError.send("),
        "loopError": line(finish, "processError("),
        "loopClear": line(finish, "lastError.send("),
        "wrap": line(route, ".map {").removeprefix(".map "),
        "forward": route.split(".sink ", 1)[1],
        "separate": line(member(device, "func pumpManager(_: PumpManager, didError error:"), "errorSubject.send("),
        "bolus": line(failed, "lastError.send("),
        "transform": transform.replace("Date()", "TestClock.now"),
        "group": group,
    }
    template = (LAB / "StatusError.swift.in").read_text()
    for name, body in fields.items():
        marker = "// LAB:" + name
        if template.count(marker) != 1:
            raise ValueError(f"review insertion point {marker}")
        template = template.replace(marker, body)
    if "// LAB:" in template:
        raise ValueError("unfilled insertion point")
    return template


def compile_program(directory, release, enabled):
    name = "Release" if release else ("Horizon" if enabled else "Control")
    program, binary = directory / (name + ".swift"), directory / name
    program.write_text(assemble(release))
    flags = ["-DTRIO_HORIZON"] if enabled else []
    sources = [] if release else sorted((APP / "Core").glob("*.swift"))
    subprocess.run(["swiftc", "-module-name", "ErrorBoundary", "-swift-version", "5", "-warnings-as-errors",
                    "-parse-as-library", *flags, *sources, program, "-o", binary], check=True)
    return binary


def scenarios():
    cases = [dict(source=route, kind=kind, sent=at, delay=delay) for route, kind, at, delay in
             itertools.product(SOURCES, ERRORS, SENT, DELAYS)]
    cases.extend(dict(source=route, kind="communication", sent=0, delay=60) for route in ("empty", "clear"))
    return cases


def display(seconds, locale):
    when = datetime.fromtimestamp(END + seconds, ZoneInfo(ZONE))
    return when.strftime("%H:%M") if locale == "de_DE" else when.strftime("%I:%M %p").lstrip("0")


def normalize(text):
    return " ".join(text.split())


def assess(locale, strings, cases, reference, control, research):
    if reference != control:
        raise ValueError("the disabled branch changed the status error")
    by_key = {}
    observed = {}
    counts = {name: 0 for name in SOURCES}
    controls = 0
    for case, before, after in zip(cases, reference, research, strict=True):
        route, kind, sent, delay = (case[k] for k in ("source", "kind", "sent", "delay"))
        if route in ("empty", "clear"):
            if before != dict(emissions=0 if route == "empty" else 2, lines=[]) or after != before:
                raise ValueError("a cleared or absent error must stay empty")
            controls += 1
            continue
        if before["emissions"] != 1 or before["stamp"] != sent + delay:
            raise ValueError("unexpected time or publication count")
        expected_title = strings[ORIGINAL].replace("%@", display(sent + delay, locale))
        if (len(before["lines"]) != 2 or normalize(before["lines"][0]) != expected_title
                or before["description"] != before["lines"][1] or not before["description"]):
            raise ValueError("unexpected original heading or description")
        if kind in TYPES:
            detail = strings[TYPES[kind]]
            if route != "loop":
                detail = strings[WRAPPER].replace("%@", detail)
            if before["description"] != detail:
                raise ValueError("unexpected error wrapper")
        # A system-generated description of uncertainDelivery is platform dependent.
        # Compare what the Swift program presented, without persisting that text.
        if (len(after["lines"]) != 2 or after["lines"][1] != before["lines"][1]
                or dict(after, lines=before["lines"]) != before):
            raise ValueError("the intervention changed more than the heading")
        if normalize(after["lines"][0]) != PREFIX[locale] + display(sent + delay, locale):
            raise ValueError("wrong source or time in the revised heading")
        key = (route, kind, sent, delay)
        if key in by_key:
            raise ValueError("duplicate observation")
        by_key[key] = before
        observed[key] = after
        counts[route] += 1
    if controls != 2 or counts != {s: 60 for s in SOURCES}:
        raise ValueError("incomplete H19 grid")

    def pairs(data, one, two):
        tests = [(data[one, kind, at, d]["lines"], data[two, kind, at, d]["lines"])
                 for kind, at, d in itertools.product(ERRORS, SENT, DELAYS)]
        return dict(total=len(tests), sameHeading=sum(a[0] == b[0] for a, b in tests),
                    sameBoth=sum(a == b for a, b in tests))

    matches = {a + "/" + b: pairs(by_key, a, b) for a, b in itertools.combinations(SOURCES, 2)}
    if matches != {a + "/" + b: pairs(observed, a, b) for a, b in itertools.combinations(SOURCES, 2)}:
        raise ValueError("the new heading changed source distinguishability")
    times = []
    replaced = []
    for sent, delay in itertools.product(SENT, DELAYS):
        rows = [by_key[route, kind, sent, delay] for route, kind in itertools.product(SOURCES, ERRORS)]
        headers = {normalize(row["lines"][0]) for row in rows}
        heading, = headers
        times.append(dict(sent=sent, delay=delay, samples=len(rows), heading=heading,
                          sameMinute=display(sent, locale) == display(sent + delay, locale)))
        revised, = {normalize(observed[r, k, sent, delay]["lines"][0]) for r, k in itertools.product(SOURCES, ERRORS)}
        replaced.append(dict(sent=sent, delay=delay, heading=revised))
    baseline = dict(loopHeadings=counts, controls=controls, pairs=matches, times=times,
                    differentMinute=sum(r["samples"] for r in times if not r["sameMinute"]),
                    changedAtOneSecond=sum(r["samples"] for r in times if r["delay"] == 1 and not r["sameMinute"]),
                    examples={r: by_key[r, "communication", 0, 0]["description"] for r in SOURCES})
    changed = {r: sum(observed[k]["lines"][0] != v["lines"][0] for k, v in by_key.items() if k[0] == r)
               for r in SOURCES}
    return baseline, dict(changed=changed, detailsPreserved=len(observed), times=replaced,
                          sourcesStillAmbiguous=matches["driver/manual"]["sameBoth"])


def evaluate():
    for path in (MANAGER, DEVICE, STATUS_VIEW):
        verify_disabled_source(path)
    cases = scenarios()
    BUILD.mkdir(parents=True, exist_ok=True)
    vocab = strings()
    reports, updated = {}, {}
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        programs = [compile_program(Path(temp), release, enabled)
                    for release, enabled in ((True, False), (False, False), (False, True))]
        for locale in LOCALES:
            results = [compare(p, locale, vocab[locale], cases) for p in programs]
            reports[locale], updated[locale] = assess(locale, vocab[locale], cases, *results)
            print(locale, "changed headings", updated[locale]["changed"],
                  "details preserved", updated[locale]["detailsPreserved"], flush=True)
    meta = dict(reference=BASE, loopkit=LOOPKIT, clock=END, timeZone=ZONE, kinds=ERRORS)
    if json.loads(BEFORE.read_text()) != dict(meta, locales=reports):
        raise ValueError("H19 reference measurements differ")
    return dict(meta, locales=updated)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, ensure_ascii=False, indent=2) + "\n")
    if json.loads(REPORT.read_text()) != measured:
        raise SystemExit("H19 measurements differ")
