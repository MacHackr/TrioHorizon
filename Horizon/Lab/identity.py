"""H2: compare the recording with the storage double, including a copied UUID."""
import argparse
from collections import Counter
import json

from frosty import BASE, LAB
from matrix import challenges, event, fixture_cases, primary
from replay import answers, normalized, paired, truth

REPORT = LAB.parent / "Results" / "H2.json"


def extra_cases():
    for fault in ("fetch-fails", "no-row", "missing-id", "save-fails", "unchanged", "clone"):
        for prior in (False, True):
            yield event("both", "report-" + fault, prior)


def expected(row, clone):
    # The double records stable row *labels* and observes the attempted save independently.
    relation = "notRead"
    if row["markResult"] != "saved":
        return row["markResult"], relation
    if row.get("selected"):
        relation = "same" if row["selected"] == row["reported"] else "different"
    if not row["sawCreation"]:
        return "noCreation", relation
    if row["missingAtWrite"]:
        return "missingID", relation
    return ("same" if row["reported"] == "new" or clone else "different"), relation


def analyze(cases, results, recordings):
    rows = []
    for case, row, trace in zip(cases, results, recordings, strict=True):
        name = case["name"]
        clone = case["condition"] == "report-clone"
        if answers(trace) != normalized(truth(row)):
            raise ValueError(f"{name}: command outcome changed")
        if (trace["mark"], trace["readToWrite"]) != expected(row, clone):
            raise ValueError(f"{name}: wrong relationship at save {trace} vs {expected(row, clone)}")
        if case["condition"] in ("late-row", "report-clone"):
            if row["selected"] != "new" or row["reported"] != "other" or trace["readToWrite"] != "different":
                raise ValueError(f"{name}: failed to exercise row substitution")
        rows.append(dict(name=name, selected=row.get("selected"), reported=row.get("reported"),
                         result=row["markResult"], creationToRead=trace["link"], creationToMark=trace["mark"],
                         readToMark=trace["readToWrite"]))
    return dict(count=len(rows), marks=Counter(r["creationToMark"] for r in rows),
                rows=Counter(r["readToMark"] for r in rows), cases=rows)


def evaluate():
    original = primary() + list(challenges()) + list(fixture_cases())
    extra = list(extra_cases())
    if (len(original), len(extra)) != (102, 12):
        raise ValueError("unexpected coverage")
    base, traces = paired(original + extra)
    n = len(original)
    return dict(reference=BASE, pairedRuns=len(base), executionDifferences=0,
                h1=analyze(original, base[:n], traces[:n]), extra=analyze(extra, base[n:], traces[n:]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the Horizon report after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    if json.loads(REPORT.read_text()) != measured:
        raise SystemExit("H2 differs from the checked-in report")
    print(measured["pairedRuns"], "matched executions per build")
    for group in ("h1", "extra"):
        print(group, dict(measured[group]["marks"]), dict(measured[group]["rows"]))
