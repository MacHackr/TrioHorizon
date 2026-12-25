"""H13. Follow H8 requests through the app to silent system boundaries."""
import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

import alerts
from extract import MANAGER, between, member, run_cases
from frosty import BASE, BUILD, LAB, ROOT, git, source
from matrix import event, primary
from replay import check_io, verify_disabled_source
from signals import LOOPKIT

REPORT = LAB.parent / "Results" / "H13.json"
SERVICES = "Trio/Sources/Services/Alerts/"
MODELS = "Trio/Sources/Models/GlucoseAlerts/"
GAPS = (-1, 0, 60, 180, 181, 299, 300, 301)
ACTIONS = ("none", "ack", "retract", "refused", "new")
SETTINGS = ("default", "mute", "tier", "disabled", "day", "night", "raisedMute", "alarmKit")
CATEGORIES = ("basal-uncertain", "bolus-occluded", "manual", "basal-error")


def receiver(release):
    def read(path):
        original = source(path)
        if not release and (ROOT / path).read_text() != original:
            raise RuntimeError(f"review changes to the notification boundary: {path}")
        return original if release else (ROOT / path).read_text()

    def service(name):
        return read(SERVICES + name + ".swift").replace("import LoopKit\n", "")

    def model(name):
        return read(MODELS + name + ".swift").replace("import LoopKit\n", "")

    def stub_background_cleanup(fragment):
        # The omitted main-actor task stops audio and cancels an AlarmKit alarm.
        cleanup = """Task { @MainActor in
            stopCriticalAudio(for: identifier)
            alarmScheduler?.cancelAlarm(for: identifier)
        }"""
        if fragment.count(cleanup) != 1:
            raise RuntimeError("review background cleanup")
        return fragment.replace(cleanup, 'Spy.record("cleanupHook")')

    loopkit = git("-C", "LoopKit", "show", f"{LOOPKIT}:LoopKit/Alert.swift")
    catalog = service("AlertCatalogRegistry")
    store = service("DeviceAlertsStore")
    manager = service("TrioAlertManager")
    concrete = manager.split("final class BaseTrioAlertManager:", 1)[1]
    audio = member(concrete, "private func playCriticalAudioFallbackIfNeeded(")
    config = read("Trio/Sources/Config/Config.swift")
    interval, = [line for line in config.splitlines() if "static let loopInterval =" in line]
    aps = source(MANAGER) if release else (ROOT / MANAGER).read_text()
    guard = between(aps, "private actor LoopGuard", "final class BaseAPSManager:")
    if guard != between(source(MANAGER), "private actor LoopGuard", "final class BaseAPSManager:"):
        raise RuntimeError("loop guard changed")
    payloads = {
        "guard": guard + "\nenum Config {\n" + interval + "\n}",
        "loopkit": between(loopkit, "public struct Alert: Equatable", "public extension Alert.Metadata")
                   + "\n" + loopkit[loopkit.index("extension Decoder {"):],
        "category": between(service("TrioAlertCategory"), "enum TrioAlertCategory:", "enum TrioAlertClassifier"),
        "vendor": service("AlertCatalogVendor"),
        "settings": "\n".join((
            between(model("DayNightOptions"), "protocol DayNightDisplayable", "struct TimeOfDay"),
            model("DeviceAlertSeverity"), model("DeviceAlertSeverityConfig"),
            between(read("Trio/Sources/Models/NotificationIdentifiers.swift"),
                    "enum NotificationCategoryIdentifier", "enum NotificationResponseAction"),
        )),
        "entries": "\n".join((
            between(catalog, "static let trioPumpEntries:", "    /// Slug"),
            member(catalog, "static func apsEntry("), member(catalog, "static func addEntry("),
        )),
        "lookup": member(store, "func isTierSnoozed(") + "\n" + member(store, "func config("),
        "filters": "\n".join((
            "extension Alert.Identifier {",
            between(read("Trio/Sources/Services/MealTimeReminder/MealTimeReminderService.swift"),
                    "static let mealTimeReminderEat =", "\n}"), "}",
            between(manager, "extension LoopKit.Alert {", "\n}").replace("LoopKit.Alert", "Alert") + "\n}",
            between(manager, "enum AlertUserInfoKey", "// MARK: - Sound loader")
            .replace("AlertMuter: ObservableObject", "AlertMuter").replace("@Published ", ""),
        )),
        "manager": "\n".join((
            member(concrete, "func issueAlert(_ alert: Alert)"),
            member(concrete, "static func applyDeviceSeverityConfig("),
            stub_background_cleanup(member(concrete, "func handleAcknowledgement(")),
            stub_background_cleanup(member(concrete, "func retractAlert(")),
        )),
        "audio": audio[:audio.index("Task { @MainActor in")].rstrip(),
        "scheduler": service("TrioUserNotificationAlertScheduler").replace("import UserNotifications\n", ""),
    }
    template = (LAB / "NotificationBoundary.swift.in").read_text()
    for name, payload in payloads.items():
        marker = "// LAB:" + name
        if template.count(marker) != 1:
            raise RuntimeError(f"missing insertion point {marker}")
        template = template.replace(marker, payload.replace("Date()", "LabClock.now"))
    if "// LAB:" in template or "import UserNotifications" in template:
        raise RuntimeError("unsafe or incomplete notification receiver")
    return template


def compile_receiver(work, release, enabled):
    path = work / "Receiver.swift"
    path.write_text(receiver(release))
    binary = work / "receiver"
    flag = ["-DTRIO_HORIZON"] if enabled else []
    subprocess.run(["swiftc", "-module-name", "Probe", "-swift-version", "5", "-parse-as-library",
                    "-warnings-as-errors", *flag, path, "-o", binary], check=True)
    return binary

def design():
    fixtures = []
    baseline = [*primary(), *alerts.variants(), *alerts.sequences(), *alerts.boundaries()]
    if len(baseline) != 449:
        raise RuntimeError("H8 design changed")
    for case in baseline:
        if not fixtures or case.get("series") is None or case.get("series") != fixtures[-1]["cases"][-1].get("series"):
            fixtures.append(dict(group="h8", action="none", setting="default", cases=[]))
        fixtures[-1]["cases"].append(case)
    serial = itertools.count(10000)

    def series(group, phases, gaps, action="none", setting="default"):
        key = next(serial)
        cases = [dict(event("both", phase), series=key, gap=gap, requested=True)
                 for phase, gap in zip(phases, gaps, strict=True)]
        fixtures.append(dict(group=group, action=action, setting=setting, cases=cases))

    for first, same, action, gap in itertools.product(("basal", "bolus"), (True, False), ACTIONS, GAPS):
        other = "bolus" if first == "basal" else "basal"
        series("pair", [first + "-uncertain", other + ("-uncertain" if same else "-occluded")], [0, gap], action)
    for gap in (299, 300):
        series("triple", ["basal-uncertain", "bolus-uncertain", "basal-uncertain"], [0, gap, 1])
    for condition, setting in itertools.product(CATEGORIES, SETTINGS):
        series("setting", [condition], [0], setting=setting)
    return fixtures


def pipeline(work, fixtures, release, enabled):
    cases = [case for f in fixtures for case in f["cases"]]
    loops = run_cases(work, cases, release, enabled, alert_code=alerts.adapter(release))
    batch = []
    offset = 0
    for fixture in fixtures:
        steps = []
        for case in fixture["cases"]:
            requests = loops[offset]["alerts"]["requests"]
            if fixture["group"] != "h8":
                key, level = alerts.requested_category(case["condition"])
                if (len(requests) != 1 or requests[0]["identifier"] !=
                        {"managerIdentifier": "trio.aps", "alertIdentifier": key}
                        or requests[0]["interruptionLevel"] != level):
                    raise RuntimeError("unexpected source request")
            steps.append(dict(requests=requests, gap=case.get("gap", 300)))
            offset += 1
        batch.append(dict(setting=fixture["setting"], action=fixture["action"], steps=steps))
    binary = compile_receiver(work, release, enabled)
    data = subprocess.check_output([binary], text=True, input=json.dumps(dict(scenarios=batch, gaps=GAPS)), timeout=90)
    return loops, batch, json.loads(data)


def expected_series(fixture):
    # Independent reference, only for immediate alerts from these four APS categories.
    last, now, result = {}, 0, []
    setting, action = fixture["setting"], fixture["action"]
    for index, step in enumerate(fixture["steps"]):
        now += step["gap"]
        events = []
        result.append(events)
        if not step["requests"]:
            continue
        request, = step["requests"]
        key = request["identifier"]["alertIdentifier"]
        critical = key in ("deliveryUncertain", "occlusion")
        events.append("issue")
        if setting in ("mute", "tier", "disabled") and not critical:
            events.append({"mute": "muted", "tier": "tierSnoozed", "disabled": "disabled"}[setting])
            continue
        if key in last and now - last[key] < 300:
            events.append("throttled")
            continue
        last[key] = now
        level = "critical" if critical or setting == "raisedMute" else (
            "active" if key == "commsTransient" else "timeSensitive")
        audio = critical != (setting == "night")
        filename = "night.caf" if setting == "night" else "test.caf"
        if audio and setting != "alarmKit":
            sound = ("critical/" if level == "critical" else "named/") + filename
        else:
            sound = "criticalZero" if not audio and level == "critical" else "none"
        events.extend(["record", "modal", "add", level, sound])
        if index == 0 and action == "refused":
            events.append("warning")
        if level == "critical" and audio:
            events.append("criticalPath/" + filename)
        if index == 0 and action in ("ack", "retract"):
            events.extend(["unschedule", "removePending", "removeDelivered", "cleanupHook"])
            events.extend(["acknowledge", "acknowledgeHook"] if action == "ack" else ["removeEntry"])
        if index == 0 and action in ("new", "retract"):
            last.clear()
    return result


def summarize(fixtures, batch, output):
    gate = []
    for gap, result in zip(GAPS, output["gate"], strict=True):
        if result != [True, gap > 180, False]:
            raise RuntimeError(f"unexpected LoopGuard result at {gap}: {result}")
        gate.append(dict(seconds=gap, afterError=result[0], afterSuccess=result[1], busy=result[2]))
    pairs, triples, settings, counts = [], [], [], {}
    for design_row, fixture, events in zip(fixtures, batch, output["scenarios"], strict=True):
        expected = expected_series(fixture)
        if events != expected:
            raise RuntimeError(f"notification mismatch in {design_row}: {events}, expected {expected}")
        group = design_row["group"]
        total = counts.setdefault(group, Counter())
        total["series"] += 1
        total["loops"] += len(events)
        for step in events:
            for marker in ("issue", "record", "modal", "add", "throttled", "warning"):
                total[marker] += step.count(marker)
            total["criticalPath"] += sum(key.startswith("criticalPath/") for key in step)
        if group == "h8":
            continue
        keys = [step["requests"][0]["identifier"]["alertIdentifier"] for step in fixture["steps"]]
        gaps = [step["gap"] for step in fixture["steps"]]
        conditions = [case["condition"] for case in design_row["cases"]]
        if group == "pair":
            pairs.append(dict(first=conditions[0].split("-")[0], same=keys[0] == keys[1],
                              seconds=gaps[1], action=fixture["action"], adds=sum("add" in e for e in events),
                              warnings=sum("warning" in e for e in events), secondHeld="throttled" in events[1]))
        elif group == "triple":
            triples.append(dict(gaps=gaps, added=["add" in e for e in events]))
        elif group == "setting":
            settings.append(dict(key=keys[0], setting=fixture["setting"], events=events[0]))
    if (counts["h8"]["issue"] != 227 or [len(pairs), len(triples), len(settings)] != [160, 2, 32]
            or counts["pair"]["issue"] != 320):
        raise RuntimeError("missing H13 control")
    return dict(reference=BASE, loopkit=LOOPKIT, programs=3, boundaryDifferences=0,
                perProgram=counts, loopGuard=gate, pairs=pairs, triples=triples, settings=settings)


def evaluate():
    verify_disabled_source(MANAGER)
    fixtures = design()
    cases = [c for f in fixtures for c in f["cases"]]
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        programs = [pipeline(Path(tmp), fixtures, *flags)
                    for flags in ((True, False), (False, False), (False, True))]
    traces = [check_io(*args, i) for i, args in enumerate(zip(cases, *(p[0] for p in programs), strict=True), 1)]
    released, batch, results = programs[0]
    for _, inputs, outputs in programs[1:]:
        if inputs != batch or outputs != results:
            raise RuntimeError("notification boundary differs between programs")
    # Repeat the H8 independent request checks and callback comparison on these exact inputs.
    alerts.assess("h8", cases[:449], released[:449], traces[:449])
    return summarize(fixtures, batch, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace H13 after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if measured != json.loads(REPORT.read_text()):
        raise RuntimeError("H13 changed")
    print("H13: 3 matched programs, 449 H8 controls, 160 pairs, 2 triples, 32 setting controls, 24 guard checks")
    for label, totals in measured["perProgram"].items():
        print(label, dict(totals))
