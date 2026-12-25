"""Compile original Swift function bodies with the small boundary doubles in Boundary.swift.in."""
import json
import os
from pathlib import Path
import subprocess

from frosty import BASE, LAB, ROOT, git, source

MANAGER = "Trio/Sources/APS/APSManager.swift"
OPEN_APS = "Trio/Sources/APS/OpenAPS/OpenAPS.swift"
RING = "Trio/Sources/Modules/Home/View/Header/LoopView.swift"
APP = ROOT / "Trio/Sources/Horizon"


def between(text, begin, end):
    if text.count(begin) != 1:
        raise ValueError(f"expected a single {begin!r}")
    start = text.index(begin)
    return text[start:text.index(end, start)].rstrip()


def member(text, begin):
    # All selected functions have the same outer indentation.
    return between(text, begin, "\n    }\n") + "\n    }"


def assemble(release=True, integrated=False, revision=None):
    if revision and release:
        raise ValueError("the reference is pinned")

    def read(rel):
        if revision:
            return git("show", f"{revision}:{rel}")
        return source(rel) if release else (ROOT / rel).read_text()

    aps, storage, ring = [read(f) for f in (MANAGER, OPEN_APS, RING)]
    mode = read("Trio/Sources/Models/DosingMode.swift")
    code = {
        "pipeline": "",
        "models": read("Trio/Sources/Models/Determination.swift") + read("Trio/Sources/Models/LoopStats.swift"),
        "mode": between(mode, "enum AutomationLevel", "    /// Modes offered in Settings.") + "\n}",
        "decimal": read("Trio/Sources/APS/Extensions/DecimalExtensions.swift"),
        "config": member(ring, "fileprivate enum Config"),
        "ring": member(ring, "static func ringColor("),
        "callbacks": between(aps, "func enactTempBasal(unitsPerHour: Double, for duration:",
                             "    func cancelBolus() async throws"),
        "storage": between(storage, "func decimalToNSDecimalNumber(", "    private func fetchPumpHistoryObjectIDs"),
        "execute": member(aps, "private func executeLoop("),
        "finalize": member(aps, "private func finalizeLoop("),
        "enact": between(aps, "private func enactDetermination()", "    private func roundDouble("),
        "loop": between(aps, "var loopStatRecord = LoopStats(", "            // End the background task"),
    }
    if integrated:
        adapter = (LAB / "Pipeline.swift.in").read_text()
        adapter = adapter.replace("// LAB:validation", member(aps, "private func determineBasal() async throws"))
        adapter = adapter.replace("// LAB:persistence", between(
            storage, "if var determination = orefDetermination, let deliverAt = determination.deliverAt {", "\n    }\n"))
        code["pipeline"] = adapter
        # Both algorithms and calls use the same release types and Decimal extension.
        code["models"] = read("Trio/Sources/Models/LoopStats.swift")
        code["decimal"] = ""
    template = (LAB / "Boundary.swift.in").read_text()
    for name, body in code.items():
        marker = "// LAB:" + name
        if template.count(marker) != 1:
            raise ValueError(f"missing insertion point {marker}")
        template = template.replace(marker, body.replace("Date()", "LabClock.now"))
    if "// LAB:" in template:
        raise ValueError("unfilled insertion point")
    return template


def run_cases(work: Path, cases, release=True, enabled=False, linked=None, deferred=False, alert_code=None,
              *, observer_variant=None):
    if enabled and release:
        raise ValueError("the reference has no recorder")
    label = "Frosty" if release else ("Horizon" if enabled else "Control")
    program = work / (label + ".swift")
    binary = work / label
    flags = ["-DTRIO_HORIZON"] if enabled else []
    files = [] if release else [*sorted((APP / "Core").glob("*.swift")), APP / "HorizonMonitor.swift"]
    if observer_variant:
        if not enabled or deferred or alert_code:
            raise ValueError("source omissions are restricted to the active observation experiment")
        code, files = observer_variant(work, linked is not None)
    else:
        code = assemble(release, linked is not None)
    program.write_text(code + (alert_code or ""))
    setup, fixtures, libraries = linked or (["-swift-version", "5", "-parse-as-library"], [], [])
    if linked:
        flags.append("-DHORIZON_PIPELINE")
    if deferred:
        flags.append("-DHORIZON_DEFERRED")
        files.append(LAB / "CallbackGate.swift")
    if alert_code:
        flags.append("-DHORIZON_ALERTS")
    subprocess.run(["swiftc", "-module-name", "LoopBoundary", *setup, "-warnings-as-errors",
                    *flags, *files, program, *fixtures, *libraries, "-o", binary], check=True)
    # Each linked variant runs the complete scenario pipeline, including repeated
    # controls. Larger omission campaigns should also work on slower hosts.
    timeout = max(120, len(cases) * 0.25) if linked else 120
    data = subprocess.check_output([binary], input=json.dumps(cases), text=True,
                                   env={**os.environ, "TZ": "Europe/Berlin"}, timeout=timeout)
    results = json.loads(data)
    if len(cases) != len(results):
        raise RuntimeError(f"incomplete replay of {BASE}")
    return results
