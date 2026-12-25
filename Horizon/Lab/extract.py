"""Compile original Swift function bodies with the small boundary doubles in Boundary.swift.in."""
import json
from pathlib import Path
import subprocess

from frosty import BASE, LAB, ROOT, source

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


def assemble(release=True):
    def read(rel):
        return source(rel) if release else (ROOT / rel).read_text()

    aps, storage, ring = [read(f) for f in (MANAGER, OPEN_APS, RING)]
    mode = read("Trio/Sources/Models/DosingMode.swift")
    code = {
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
    template = (LAB / "Boundary.swift.in").read_text()
    for name, body in code.items():
        marker = "// LAB:" + name
        if template.count(marker) != 1:
            raise ValueError(f"missing insertion point {marker}")
        template = template.replace(marker, body.replace("Date()", "LabClock.now"))
    if "// LAB:" in template:
        raise ValueError("unfilled insertion point")
    return template


def run_cases(work: Path, cases, release=True, enabled=False):
    if enabled and release:
        raise ValueError("the reference has no recorder")
    label = "Frosty" if release else ("Horizon" if enabled else "Control")
    program = work / (label + ".swift")
    program.write_text(assemble(release))
    binary = work / label
    flags = ["-DTRIO_HORIZON"] if enabled else []
    files = [] if release else [*sorted((APP / "Core").glob("*.swift")), APP / "HorizonMonitor.swift"]
    subprocess.run(["swiftc", "-module-name", "LoopBoundary", "-swift-version", "5", "-parse-as-library", "-warnings-as-errors",
                    *flags, *files, program, "-o", binary], check=True)
    data = subprocess.check_output([binary], input=json.dumps(cases), text=True)
    results = json.loads(data)
    if len(cases) != len(results):
        raise RuntimeError(f"incomplete replay of {BASE}")
    return results
