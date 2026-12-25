"""Exact source boundary for the two H14 branch witnesses, including the active build."""
import subprocess

from extract import MANAGER
from frosty import BASE, ROOT

START = b"        let (rateDecimal, durationInSeconds, smbToDeliver) = try await setValues(determinationID: determinationID)\n"
END = b"        return true\n    }\n\n    private func setValues("
POSITIVE = b"            entered.%s = true\n"
SKIPPED = b"        } else {\n            entered.%s = false\n"


def between_decisions(source):
    if source.count(START) != 1 or source.count(END) != 1:
        raise ValueError("review the enactment boundaries")
    start = source.index(START) + len(START)
    return source[start:source.index(END, start)]


def instrument(original):
    """Insert observations only. Do not copy any condition, number, logger or driver call here."""
    lines = original.splitlines(keepends=True)
    branches = iter((b"basal", b"bolus"))
    result = [
        b"        #if TRIO_HORIZON\n",
        b"        // Both decisions below must match the release, checked by Horizon/Lab/branch_source.py.\n",
        b"        let horizon = HorizonRun.current\n",
        b"        var entered = HorizonBranches()\n",
        b"        defer { horizon?.recordBranches(entered) }\n",
    ]
    current = None
    for line in lines:
        if line.startswith(b"        if let ") and line.endswith(b" {\n"):
            current = next(branches)
            result.extend((line, POSITIVE % current))
        elif line == b"        }\n":
            if current is None:
                raise ValueError("unexpected control structure")
            result.extend((SKIPPED % current, line))
            current = None
        else:
            result.append(line)
    if current is not None or next(branches, None) is not None:
        raise ValueError("review both decision paths")
    return b"".join(result) + b"        #else\n" + original + b"        #endif\n"


def release_decisions():
    return between_decisions(subprocess.check_output(["git", "show", f"{BASE}:{MANAGER}"], cwd=ROOT))


def check_active(source):
    if between_decisions(source) != instrument(release_decisions()):
        raise ValueError("the active or disabled decision path differs from the release and its fixed observations")


if __name__ == "__main__":
    check_active((ROOT / MANAGER).read_bytes())
    print("Both branch bodies verified against the exact release with fixed observation insertions.")
