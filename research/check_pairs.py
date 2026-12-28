"""Verify two hypothetical completions of aggregate reports, offline.

Run with "python research/check_pairs.py". The original CSV is read only.
The alternate rows are mathematical witnesses, never model observations.

Discovery: pick one of the first four columns and flip it on one Django
row from each of the eight source-parity cells. To preserve all pairs,
the last seven columns must have identical sums on the 0->1 and 1->0
rows. Match those two seven-dimensional sums over candidate row choices.
For the odd source parity, balance the residual by also swapping the
chosen bit on two rows identical on the other three focal columns.
That extra swap leaves the four-column histogram unchanged.
"""

import csv
from collections import Counter
from itertools import combinations, product
from math import comb, prod
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "examples" / "verified.csv"
PROJECT = "django__django"
# Signed change of each even cell, zero-based column, task suffixes, count.
WITNESSES = (
    (+1, 1, (12273, 14376, 11728, 16256, 12406, 13112, 14053, 16560, 13344, 11141), 0),
    (-1, 2, (14140, 13925, 13406, 11964, 11815, 15022, 15695, 16642), 39744),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_rows():
    with DATA.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        require(header[:2] == ["task", "group"] and len(header) == 13, "header")
        rows = {}
        for task, group, *cells in reader:
            require(task not in rows and task and group, "task or group")
            require(len(cells) == 11 and set(cells) <= {"0", "1"}, "binary scores")
            rows[task] = group, "".join(cells)
    require(len(rows) == 500, "expected 500 tasks")
    return rows


def marginal(rows, columns):
    return Counter((g, "".join(bits[i] for i in columns)) for g, bits in rows.values())


def count_switches(histogram, groups):
    # Specific to the score gaps of this cohort. The six fixed omissions
    # must remove (6, 1, 1, 0) passes in addition to the four pivots.
    pivots = sum(prod(histogram[g, p] for p in ("1000", "0100", "0010", "0001"))
                 for g in groups)
    cells = Counter()
    for (_, pattern), count in histogram.items():
        cells[pattern] += count
    if not pivots:
        return 0
    left = cells["1000"] - 1
    return pivots * (comb(left, 5) * cells["1110"]
                     + comb(left, 4) * cells["1100"] * cells["1010"])


def main():
    rows = read_rows()
    groups = {g for g, _ in rows.values()}
    scores = [sum(b[i] == "1" for _, b in rows.values()) for i in range(11)]
    require(scores[:4] == [384, 379, 379, 378] and max(scores[4:]) == 364, "cohort")
    baseline = marginal(rows, range(4))
    require(count_switches(baseline, groups) == 3450, "observed count")
    checks = [*combinations(range(11), 2), *combinations(range(4), 3)]
    for step, col, ids, expected in WITNESSES:
        other = rows.copy()
        for suffix in ids:
            key = f"{PROJECT}-{suffix}"
            group, bits = other[key]
            require(group == PROJECT, "unexpected project")
            other[key] = group, bits[:col] + str(1 - int(bits[col])) + bits[col + 1:]
        for cols in checks:
            require(marginal(rows, cols) == marginal(other, cols), f"changed {cols}")
        after = marginal(other, range(4))
        for group in groups:
            for pattern in map("".join, product("01", repeat=4)):
                delta = after[group, pattern] - baseline[group, pattern]
                want = step * (-1) ** pattern.count("1") if group == PROJECT else 0
                require(delta == want, f"wrong change for {group} {pattern}")
        require(count_switches(after, groups) == expected, "hypothetical count")
        print(f"Hypothetical shift {step:+d} | 55 pairs and 4 focal triples match "
              f"by group | {expected:,} constructions at core size 490")


if __name__ == "__main__":
    main()
