"""Check the read-only experiment boundary and the isolated iOS compilation guard."""
from pathlib import Path
import subprocess
import tempfile

from branch_source import check_active
from extract import APP, MANAGER, OPEN_APS, RING
from frosty import BASE, BUILD, ROOT, git
from replay import DEVICE, STATUS_VIEW, verify_disabled_source

ORIGINAL = (MANAGER, OPEN_APS, DEVICE, STATUS_VIEW, RING)
PANEL_TEST = "TrioTests/HorizonPanelTests.swift"
DEVICE_TARGET = "arm64-apple-ios17.6"
SIMULATORS = ("arm64-apple-ios17.6-simulator", "x86_64-apple-ios17.6-simulator")


def revision():
    git("merge-base", "--is-ancestor", BASE, "HEAD")
    for ref in ("refs/heads/baseline/v1.1.0", "refs/remotes/origin/baseline/v1.1.0"):
        matches = git("for-each-ref", "--format=%(objectname)", ref).splitlines()
        if matches and matches != [BASE]:
            raise RuntimeError(f"unexpected {ref}: {matches}")
    # Restrict inspection to tracked product, project and dependency inputs of the release.
    paths = [name for name in git("ls-tree", "--name-only", "-z", BASE).split("\0")
             if name and not name.endswith(".md")]
    changes = set(git("diff", "--name-only", "-z", "--no-renames", BASE, "--", *paths).split("\0"))
    changes.update(git("ls-files", "-z", "--others", "--exclude-standard", "--", "Trio", "TrioTests").split("\0"))
    additions = [*APP.rglob("*.swift"), ROOT / PANEL_TEST]
    allowed = {*ORIGINAL, *(str(path.relative_to(ROOT)) for path in additions), ""}
    if unexpected := changes - allowed:
        raise RuntimeError("unreviewed changes to release inputs: " + ", ".join(sorted(unexpected)))
    for path in ORIGINAL:
        verify_disabled_source(path)
    check_active((ROOT / MANAGER).read_bytes())
    if (ROOT / "Horizon/Sources/HorizonCore").resolve() != APP / "Core":
        raise RuntimeError("Swift package does not use the app's research files")
    for path in additions:
        flag = "#if TRIO_HORIZON"
        if path == ROOT / PANEL_TEST:
            flag += " && targetEnvironment(simulator)"
        if path.is_symlink() or not path.read_text().startswith(flag + "\n"):
            raise RuntimeError(f"review the opt-in flag in {path}")
    return additions


def compile_guard(additions):
    # No Apple SDK is needed to evaluate just this conditional with the Swift frontend.
    prefix = (APP / "HorizonMonitor.swift").read_text().split("import Foundation", 1)[0]
    message = "Trio Horizon is a simulation-only research feature. Use an iOS simulator."
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        probe = Path(tmp) / "SimulatorGuard.swift"
        probe.write_text(prefix + "#endif\n")
        for target in (DEVICE_TARGET, *SIMULATORS):
            for enabled in (False, True):
                flags = ["-DTRIO_HORIZON"] if enabled else []
                proc = subprocess.run(["swiftc", "-frontend", "-typecheck", "-parse-stdlib", "-target", target,
                                       *flags, probe], cwd=ROOT, text=True, capture_output=True)
                if enabled and target == DEVICE_TARGET:
                    if proc.returncode != 1 or "error: " + message not in proc.stderr:
                        raise RuntimeError("the isolated guard did not reject the device target as expected")
                elif proc.returncode:
                    raise RuntimeError(proc.stderr)
    for flags in ([], ["-DTRIO_HORIZON"]):
        subprocess.run(["swiftc", "-frontend", "-parse", "-target", SIMULATORS[0],
                        *flags, *ORIGINAL, *additions], cwd=ROOT, check=True)
    subprocess.run(["swiftc", "-frontend", "-typecheck", "-parse-stdlib", "-target", DEVICE_TARGET,
                    *additions], cwd=ROOT, check=True)


if __name__ == "__main__":
    compile_guard(revision())
    print(f"Release inputs, {len(ORIGINAL)} disabled files, active branch sources, syntax and six isolated guard checks passed.")
    print("No iOS SDK or whole-app build is exercised by these checks.")
