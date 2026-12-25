"""H9. Information limits with bounded losses or misassigned diagnostic lines."""
import argparse
from collections import defaultdict
from functools import lru_cache
import itertools
import json

import connected
from frosty import BASE, LAB
from matrix import primary, truth, view
from replay import answers, normalized, paired

REPORT = LAB.parent / "Results" / "H9.json"
MARKERS = ("basalReturned", "bolusReturned", "basalFailed", "bolusFailed")
# Bits 0 and 1 are info, bits 2 and 3 are debug. A line conveys no error subtype.
SUBSETS = [tuple(name for j, name in enumerate(MARKERS) if i & (1 << j)) for i in range(16)]
MODELS = ("exact", "omit", "insert", "either", "oneEach", "anyLoss")


def deletions(word):
    return {word[:i] + word[i+1:] for i in range(len(word))}


def insertions(word, alphabet):
    return {word[:i] + (token,) + word[i:] for i in range(len(word) + 1) for token in alphabet}


@lru_cache(maxsize=None)
def outputs(word, alphabet, model):
    """The unaltered sequence is always among the possibilities."""
    result = {word}
    if model in ("omit", "either", "oneEach"):
        result |= deletions(word)
    if model in ("insert", "either", "oneEach"):
        result |= insertions(word, alphabet)
    if model == "oneEach":
        for reduced in deletions(word):
            result |= insertions(reduced, alphabet)
    if model == "anyLoss":
        for length in range(len(word)):
            result.update(itertools.combinations(word, length))
    if model not in MODELS:
        raise ValueError(model)
    return frozenset(result)


@lru_cache(maxsize=None)
def excess(x, y):
    """Independent check via the longest common subsequence of two originals."""
    lengths = [0] * (len(y) + 1)
    for symbol in x:
        previous = lengths
        lengths = [0]
        for j, other in enumerate(y, start=1):
            lengths.append(previous[j-1] + 1 if symbol == other else max(previous[j], lengths[-1]))
    return len(x) - lengths[-1], len(y) - lengths[-1]


def confusable(x, y, model):
    """Can two different inputs produce at least one identical observation?"""
    a, b = excess(x, y)
    if model == "exact":
        return a + b == 0
    if model in ("omit", "insert"):
        return max(a, b) <= 1
    if model == "either":
        return a + b <= 2
    if model == "oneEach":
        return max(a, b) <= 2
    if model == "anyLoss":
        return True
    raise ValueError(model)


def examine(keys, truths, words, alphabet, model):
    """Only sources that agree on a reply can support it. Count each question once."""
    possible = defaultdict(set)
    clusters = defaultdict(list)
    observations = [outputs(word, alphabet, model) for word in words]
    for i, key in enumerate(keys):
        clusters[key].append(i)
        for out in observations[i]:
            possible[key, out].add(i)

    unchanged = guaranteed = complete = 0
    witness = None
    for i, key in enumerate(keys):
        peers = set().union(*(possible[key, v] for v in observations[i]))
        expected = {j for j in clusters[key] if confusable(words[i], words[j], model)}
        if peers != expected or i not in peers:
            raise ValueError("the enumeration and the sequence distance disagree")

        def count(origins):
            return sum(len({truths[j][k] for j in origins}) == 1 for k in (0, 1))

        clean = count(possible[key, words[i]])
        robust = count(peers)
        if clean < robust:
            raise ValueError("guarantee stronger than clean reception")
        unchanged += clean
        guaranteed += robust
        complete += robust == 2
        if robust < 2 and witness is None:
            j = min(j for j in peers if truths[j] != truths[i])
            common = min(observations[i] & observations[j], key=lambda v: (len(v), v))
            witness = dict(first=i+1, second=j+1, received=list(common))
    return dict(unchanged=unchanged, guaranteed=guaranteed, complete=complete), witness


def two_call_failure(error, observed, allow_replacement=False):
    """Constructive check, restricted to known two-action plans with a driver error.

    The three markers were selected after the subset analysis. This function has
    no access to the case library. A failure's type comes from B, not the marker.
    """
    if error not in ("communication", "uncertainDelivery"):
        raise ValueError("outside the two driver errors")
    failure = normalized((error,))[0]
    candidates = []
    for word, replies in [(("basalFailed",), (failure, "notCalled")),
                          (("basalReturned", "bolusFailed"), ("returned", failure))]:
        missing, extra = excess(word, observed)
        if (max(missing, extra) if allow_replacement else missing + extra) <= 1:
            candidates.append(replies)
    return candidates[0] if len(candidates) == 1 else (None, None)


def verify_rule(tests, results):
    alphabet = SUBSETS[13]
    failures = [r for c, r in zip(tests, results, strict=True)
                if c["plan"] == "both" and r.get("error") in ("communication", "uncertainDelivery")]
    summary = {"eligible": len(failures)}
    for model in ("either", "oneEach"):
        supported = withheld = 0
        for row in failures:
            word = tuple(m for m in row["markers"] if m in alphabet)
            for observed in outputs(word, alphabet, model):
                result = two_call_failure(row["error"], observed, allow_replacement=model == "oneEach")
                if result == normalized(truth(row)):
                    supported += 1
                elif result == (None, None):
                    withheld += 1
                else:
                    raise ValueError("constructed alternative made an unsupported claim")
        if not failures or (withheld == 0) != (model == "either"):
            raise ValueError("unexpected ambiguity in the constructive check")
        summary[model] = dict(correctPairs=supported, withheldPairs=withheld, wrongPairs=0)
    return summary


def analyze(tests, results, prior_scores):
    outcomes = [normalized(truth(row)) for row in results]
    originals = [tuple(r["markers"]) for r in results]
    total = 2 * len(results)
    fields = {layer: [view(c, r, layer == "extended") for c, r in zip(tests, results, strict=True)]
              for layer in ("status", "extended")}
    evidence = []
    ids = {layer: {key: i for i, key in enumerate(dict.fromkeys(keys), 1)} for layer, keys in fields.items()}
    for i, c in enumerate(tests):
        evidence.append(dict(name=c["name"], markers=list(originals[i]), replies=list(outcomes[i]),
                             groups={layer: ids[layer][keys[i]] for layer, keys in fields.items()}))
    report = dict(questions=total, cases=evidence, scores={}, twoCallCheck=verify_rule(tests, results))
    for layer, keys in fields.items():
        scores = {}
        for model in MODELS:
            comparisons = []
            for alphabet in SUBSETS:
                words = [tuple(m for m in word if m in alphabet) for word in originals]
                comparisons.append(examine(keys, outcomes, words, alphabet, model))
            series = {key: [c[key] for c, _ in comparisons]
                      for key in ("unchanged", "guaranteed", "complete")}
            for key, counts in series.items():
                for i, val in enumerate(counts):
                    for j in range(len(counts)):
                        if (j & i) == i and val > counts[j]:
                            raise ValueError(f"{layer}/{model}/{key}: marker subset beats its superset")
            if series["guaranteed"][0] != prior_scores[layer]["correct"]:
                raise ValueError(f"{layer}: baseline not reproduced")
            if model == "exact" and layer == "extended" and series["guaranteed"][1] != total:
                raise ValueError("H3a/H5 not reproduced")
            winners = [i for i, n in enumerate(series["guaranteed"]) if n == total]
            minimum = min((i.bit_count() for i in winners), default=None)
            series["smallestFullMasks"] = [i for i in winners if i.bit_count() == minimum]
            series["allMarkersWitness"] = comparisons[-1][1]
            scores[model] = series
        report["scores"][layer] = scores
    return report


def observe(cases, integrated):
    rows, traces = paired(cases, integrated=integrated)
    for case, row, trace in zip(cases, rows, traces, strict=True):
        expected = [c["kind"] + ("Returned" if c["result"] == "returned" else "Failed") for c in row["calls"]]
        if row["markers"] != expected or normalized(truth(row)) != answers(trace):
            raise ValueError(case["name"] + ": unexpected log or observer result")
    return rows


def evaluate():
    tests = primary()
    rows = observe(tests, False)
    inputs, shapes = zip(*connected.cases(), strict=True)
    linked = observe(inputs, True)
    filtered = [(dict(case, plan=shape), row) for case, shape, row in zip(inputs, shapes, linked, strict=True)
                if not case["prior"]]
    if (len(rows), len(linked), len(filtered)) != (48, 70, 56):
        raise ValueError("changed coverage")
    h1 = json.loads((REPORT.parent / "H1.json").read_text())
    h5 = json.loads((REPORT.parent / "H5.json").read_text())
    selected, results = zip(*filtered, strict=True)
    return dict(reference=BASE, pairedRuns={"H1": len(rows), "H5": len(linked)}, markerOrder=list(MARKERS),
                executionDifferences=0, H1=analyze(tests, rows, h1["primary"]["scores"]),
                H5=analyze(selected, results, h5["noPriorScores"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh H9 after review")
    args = parser.parse_args()
    measured = evaluate()
    if args.write:
        REPORT.write_text(json.dumps(measured, indent=2, sort_keys=True) + "\n")
    elif measured != json.loads(REPORT.read_text()):
        raise RuntimeError(f"review differences from {REPORT.name}")
    print("H9: 48 + 70 runs per build. Log site sequences and compared observations agree.")
    for group in ("H1", "H5"):
        for level, result in measured[group]["scores"].items():
            for channel, values in result.items():
                print(group, level, channel, "guaranteed (none / basal info / both info / all)",
                      [values["guaranteed"][i] for i in (0, 1, 3, 15)],
                      "minimum masks", values["smallestFullMasks"])
