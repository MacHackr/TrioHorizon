"""Balanced candidate orders with matched prior-success controls. No participant assignment."""
import argparse
from collections import Counter, defaultdict
import csv
from io import StringIO
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).parent
VIEWS = ("R", "K", "H")
# One existing viewer fixture per path. Each has a second H1 case with opposite prehistory.
SETS = {"A": (46, 15, 42, 17), "B": (48, 9, 25, 11), "C": (40, 21, 44, 5)}
# Prior success for one of the two error tasks and one of the two non-error tasks per block.
PRIOR = {"A": {0, 2}, "B": {1, 3}, "C": {0, 3}}
# All 12 ordered neighbouring pairs occur once over these four permutations.
ORDERS = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))


def variant(number, prior):
    return (number - 1) % 24 + 1 + 24 * int(prior)


def answer_key():
    rows = json.loads((HERE.parent / "Results/H1.json").read_text())["primary"]["cases"]
    selected = {}
    for family, ids in SETS.items():
        for position, viewer in enumerate(ids):
            for prior in (False, True):
                identifier = variant(viewer, prior)
                row, anchor = rows[identifier - 1], rows[viewer - 1]
                fixture = row["case"]
                replies = tuple(row["truth"])
                if row["horizon"] != row["truth"] or identifier in selected:
                    raise ValueError(f"unverified or repeated task {identifier}")
                if any(row[key] != anchor[key] for key in ("truth", "link", "outcome", "failure", "saveFailed")):
                    raise ValueError("the two prehistories have different projected endpoints")
                if any(fixture[key] != anchor["case"][key] for key in ("mode", "plan", "condition", "elapsed")):
                    raise ValueError("not a matched pair")
                families = ("uncertainDelivery" in replies, "error" in replies,
                            replies == ("notCalled", "notCalled"), "returned" in replies and not row["failure"])
                if not families[position] or fixture["prior"] != prior:
                    raise ValueError(f"task has changed: {fixture['name']}")
                selected[identifier] = (family, position + 1, identifier, int(prior), viewer, fixture["name"], *replies)
    return selected


def orders():
    """Each sextet rotates the views and case sets in both directions."""
    sequence = 0
    layouts = product((False, True), (1, -1), range(3), range(4))
    for sextet, (invert, orientation, offset, start) in enumerate(layouts, 1):
        for direction, initial in product((1, -1), range(3)):
            sequence += 1
            reverse = invert != (direction == -1)
            blocks = []
            for period in range(3):
                view = VIEWS[(initial + direction * period) % 3]
                family = tuple(SETS)[(offset + orientation * (direction * period - initial)) % 3]
                order = ORDERS[(start + period) % 4]
                tasks = [variant(SETS[family][i], (i in PRIOR[family]) != reverse) for i in order]
                blocks.append((view, family, *tasks))
            yield sequence, sextet, blocks


def require_uniform(counts, n, value):
    if len(counts) != n or set(counts.values()) != {value}:
        raise ValueError(f"unbalanced allocation: {counts}")


def check(layouts, keys):
    combinations, tasks, neighbours = Counter(), Counter(), Counter()
    sextets, batches = defaultdict(list), defaultdict(list)
    counterparts = defaultdict(list)
    for _, sextet, blocks in layouts:
        if len(blocks) != 3 or {b[0] for b in blocks} != set(VIEWS) or {b[1] for b in blocks} != set(SETS):
            raise ValueError("views or task sets missing")
        ids = [item for _, _, *group in blocks for item in group]
        if len(ids) != 12 or len({keys[i][4] for i in ids}) != 12:
            raise ValueError("a path was missed or repeated")
        prior_per_type = Counter(keys[i][1] for i in ids if keys[i][3])
        if sorted(prior_per_type.values()) != [1, 1, 2, 2]:
            raise ValueError("prehistory predicts a task family")
        sextets[sextet].append(blocks)
        batches[(sextet - 1) // 4].append(blocks)
        signature = tuple((v, s, *(keys[i][4] for i in items)) for v, s, *items in blocks)
        counterparts[signature].append([keys[i][3] for i in ids])
        for period, (view, family, *items) in enumerate(blocks):
            if any(keys[i][0] != family for i in items):
                raise ValueError("incorrect task set")
            require_uniform(Counter((keys[i][1] <= 2, keys[i][3]) for i in items), 4, 1)
            combinations[period, view, family] += 1
            for index, item in enumerate(items):
                tasks[view, item, index] += 1
        for a, b in zip(blocks, blocks[1:]):
            neighbours[a[0], b[0], a[1], b[1]] += 1
    require_uniform(combinations, 27, 32)
    require_uniform(tasks, 288, 12)
    require_uniform(neighbours, 36, 16)
    require_uniform(Counter((a, b) for order in ORDERS for a, b in zip(order, order[1:])), 12, 1)
    if len(counterparts) != 144 or len(sextets) != 48 or len(batches) != 12:
        raise ValueError("review the design size")
    for pair in counterparts.values():
        if len(pair) != 2 or any(a == b for a, b in zip(*pair, strict=True)):
            raise ValueError("a layout lacks its exact opposite prehistory")
    for six in sextets.values():
        for column in (0, 1):
            require_uniform(Counter(tuple(b[column] for b in blocks) for blocks in six), 6, 1)
        require_uniform(Counter((v, item) for blocks in six for v, _, *ids in blocks for item in ids), 72, 1)
    for batch in batches.values():
        require_uniform(Counter((v, item, position) for blocks in batch for v, _, *ids in blocks
                                for position, item in enumerate(ids)), 288, 1)


def serialize(records):
    out = StringIO()
    csv.writer(out, lineterminator="\n").writerows(records)
    return out.getvalue()


def outputs():
    keys = answer_key()
    layouts = list(orders())
    check(layouts, keys)
    answer_header = ["set", "task", "case", "prior", "viewer", "fixture", "basal", "bolus"]
    layout_header = ["layout", "sextet"] + [f"{i}_{field}" for i in range(1, 4)
                                           for field in ("view", "set", "case1", "case2", "case3", "case4")]
    return {
        "cases.csv": serialize([answer_header, *keys.values()]),
        "orders.csv": serialize([layout_header] + [[n, group, *sum(blocks, ())] for n, group, blocks in layouts])
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the two synthetic material files")
    args = parser.parse_args()
    for filename, value in outputs().items():
        target = HERE / filename
        if args.write:
            target.write_text(value)
        if not target.exists() or target.read_text() != value:
            raise SystemExit(f"stale study materials in {target}")
    print("Verified 12 paired tasks, 24 H1 cases and 288 candidate orders in 48 sextets. No participants assigned.")
