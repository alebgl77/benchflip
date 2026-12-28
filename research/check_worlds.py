"""Independent, exhaustive check of the four-column SWE-bench example.

Run with Python 3.10+ from any directory. Uses only the standard library and
examples/verified.csv. The alternatives are tables of counts, not new runs.
Only the top four systems' three-way margins within each repository are fixed.
"""

import csv
from itertools import combinations, product
import json
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / "examples" / "verified.csv"
BITS = (8, 4, 2, 1)  # A, B, C, D in descending full-table order
DJANGO = "django__django"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_source():
    with DATA.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        header = next(reader)
        require(header[:2] == ["task", "group"] and len(header) == 13, "changed header")
        records = list(reader)
    require(len(records) == len({row[0] for row in records}) == 500, "unexpected task IDs")
    totals = [0] * 11
    groups = {}
    for task, group, *outcomes in records:
        require(len(outcomes) == 11 and set(outcomes) <= {"0", "1"}, "non-binary result")
        require(task.rsplit("-", 1)[0] == group, "wrong repository")
        for j, entry in enumerate(outcomes):
            totals[j] += int(entry)
        groups.setdefault(group, [0] * 16)[int("".join(outcomes[:4]), 2)] += 1

    require(len(groups) == 12 and totals[:4] == [384, 379, 379, 378], "cohort changed")
    require(max(totals[4:]) == 364, "unexpected fifth score")
    # With <=10 omissions no lower system can tie the first. Four winners
    # require four tied leaders. D must keep a pass outside, so the tie is
    # <=377. A must lose >=7 passes and miss three separate rival pivots.
    minimum_outside = totals[0] - (totals[3] - 1) + 3
    require(totals[0] - minimum_outside > max(totals[4:]), "lower competitor can tie")
    require(minimum_outside == 10, "unexpected core bound")
    return {g: tuple(groups[g]) for g in sorted(groups)}


def triples(cells):
    """32 labelled counts including zero counts, 8 for each omitted column."""
    return {(bit, key): cells[key] + cells[key | bit]
            for bit in BITS for key in range(16) if not key & bit}


def reconstruct(margins):
    """Enumerate 0000 then propagate via one known edge per cell.

    Flipping the lowest set bit gives a previously computed neighbor. Every
    feasible table is visited because its 0000 count lies in this interval
    and each successive count is forced by one of the supplied margins.
    """
    for first in range(1 + min(margins[bit, 0] for bit in BITS)):
        cells = [first]
        for key in range(1, 16):
            bit = key & -key
            lower = key ^ bit
            cells.append(margins[bit, lower] - cells[lower])
        if min(cells) >= 0 and triples(cells) == margins:
            yield tuple(cells)


def enumerate_switches(table):
    """Count valid four-panel families and distinct sets of retained rows.

    Use synthetic integer row labels inside each group/profile cell. Relabeling
    rows preserves both counts. Keeping a set of ten-bit complements avoids
    double counting a core that allows multiple choices for the leader's pivot.
    """
    serial = 0
    candidates = []
    codes = {}
    repositories = []
    for group, cells in table.items():
        slots = {bit: [] for bit in BITS}
        for profile, multiplicity in enumerate(cells):
            for _ in range(multiplicity):
                serial += 1
                row = 1 << serial
                if profile in slots:
                    slots[profile].append(row)
                # Six fixed omissions must all pass A and fail D. Encode
                # their B and C successes as base-8 digits without carries.
                if profile & 8 and not profile & 1:
                    candidates.append(row)
                    codes[row] = (8 if profile & 4 else 0) + (1 if profile & 2 else 0)
        if all(slots.values()):
            repositories.append((group, slots))
    require(serial == 500, "row count changed")
    families = 0
    cores = set()
    # The four outside pivots remove one pass per contender. To tie at
    # 377, the remaining six removals must have totals (6, 1, 1, 0).
    for six in combinations(candidates, 6):
        if sum(map(codes.__getitem__, six)) != 9:
            continue
        fixed = sum(six)
        for _, slots in repositories:
            available = [[r for r in slots[bit] if not r & fixed] for bit in BITS]
            for picks in product(*available):
                outside = fixed | sum(picks)
                require(outside.bit_count() == 10, "overlapping omissions")
                families += 1
                cores.add(outside)
    return dict(constructions=families, distinct_cores=len(cores),
                pivot_repositories=[g for g, _ in repositories])


def check_worlds():
    original = read_source()
    margins = {g: triples(cells) for g, cells in original.items()}
    require(sum(map(len, margins.values())) == 384, "incomplete triple checks")
    spaces = {g: list(reconstruct(triples_)) for g, triples_ in margins.items()}
    require([g for g in spaces if len(spaces[g]) > 1] == [DJANGO], "unexpected ambiguity")
    rows = []
    for cells in product(*spaces.values()):
        table = dict(zip(spaces, cells))
        require({g: triples(c) for g, c in table.items()} == margins, "triple mismatch")
        totals = [sum(n for c in cells for p, n in enumerate(c) if p & bit) for bit in BITS]
        require(totals == [384, 379, 379, 378], "full scores changed")
        rows.append(dict(observed=table == original, django_0000=table[DJANGO][0],
                         django_cells_0000_to_1111=table[DJANGO], **enumerate_switches(table)))

    signatures = [(r["django_0000"], r["observed"], r["constructions"], r["distinct_cores"])
                  for r in rows]
    require(signatures == [(28, False, 39744, 25344), (29, True, 3450, 3450),
                           (30, False, 0, 0)], "unexpected enumeration")
    return dict(triple_counts_checked_per_table=384, maximum_core_bound=490, tables=rows)


if __name__ == "__main__":
    print(json.dumps(check_worlds(), indent=2))
