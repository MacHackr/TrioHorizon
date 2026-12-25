"""Generate candidate orders and synthetic answer keys only. No participants or data collection."""
import argparse
from collections import Counter
import csv
from io import StringIO
from itertools import permutations, product
import json
from pathlib import Path

HERE = Path(__file__).parent
VIEWS = ("R", "K", "H")
SETS = {"A": (46, 15, 42, 17), "B": (48, 9, 25, 11), "C": (40, 21, 44, 5)}
# Each row permutes the four task families. All 12 ordered neighbouring pairs occur once.
ORDERS = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))


def answer_key():
    rows = json.loads((HERE.parent / "Results/H1.json").read_text())["primary"]["cases"]
    selected = {}
    for family, ids in SETS.items():
        for position, identifier in enumerate(ids):
            row = rows[identifier - 1]
            replies = tuple(row["truth"])
            if row["horizon"] != row["truth"] or identifier in selected:
                raise ValueError(f"unverified or repeated task {identifier}")
            families = ("uncertainDelivery" in replies, "error" in replies,
                        replies == ("notCalled", "notCalled"), "returned" in replies and not row["failure"])
            if not families[position] or row["case"]["prior"] != (position in (0, 2)):
                raise ValueError(f"task has changed: {row['case']['name']}")
            selected[identifier] = (family, position + 1, identifier, row["case"]["name"], *replies)
    return selected


def orders():
    layouts = product(permutations(VIEWS), permutations(SETS), range(4))
    for n, (views, sets, start) in enumerate(layouts, 1):
        blocks = []
        for period, (view, family) in enumerate(zip(views, sets, strict=True)):
            order = ORDERS[(start + period) % 4]
            blocks.append((view, family, *(SETS[family][i] for i in order)))
        yield n, blocks


def require_uniform(counts, n, value):
    if len(counts) != n or set(counts.values()) != {value}:
        raise ValueError(f"unbalanced allocation: {counts}")


def check(layouts, keys):
    combinations, tasks, neighbours = Counter(), Counter(), Counter()
    for _, blocks in layouts:
        per_person = [item for _, _, *ids in blocks for item in ids]
        if len(per_person) != 12 or set(per_person) != set(keys):
            raise ValueError("a scenario was missed or repeated")
        for period, (view, family, *ids) in enumerate(blocks):
            combinations[period, view, family] += 1
            for index, item in enumerate(ids):
                tasks[view, item, index] += 1
        for a, b in zip(blocks, blocks[1:]):
            neighbours[a[0], b[0], a[1], b[1]] += 1
    require_uniform(combinations, 27, 16)
    require_uniform(tasks, 144, 12)
    require_uniform(neighbours, 36, 8)
    require_uniform(Counter((a, b) for order in ORDERS for a, b in zip(order, order[1:])), 12, 1)


def serialize(records):
    out = StringIO()
    csv.writer(out, lineterminator="\n").writerows(records)
    return out.getvalue()


def outputs():
    keys = answer_key()
    layouts = list(orders())
    check(layouts, keys)
    answer_header = ["set", "task", "case", "fixture", "basal", "bolus"]
    layout_header = ["layout"] + [f"{i}_{field}" for i in range(1, 4)
                                  for field in ("view", "set", "case1", "case2", "case3", "case4")]
    return {
        "cases.csv": serialize([answer_header, *keys.values()]),
        "orders.csv": serialize([layout_header] + [[n, *sum(blocks, ())] for n, blocks in layouts])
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
    print("Verified 12 distinct synthetic tasks and 144 candidate orders. No participants assigned.")
