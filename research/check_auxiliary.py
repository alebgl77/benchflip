"""What if the release includes triples involving other systems?

Exact, snapshot-specific feasibility check. No optimization package required.
Run with python -B research/check_auxiliary.py from the project root.
"""

import csv
from itertools import product
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "examples" / "verified.csv"
EXPECTED = ("Claude 4.5 Opus (high)", "Gemini 3 Flash (high)",
            "MiniMax M2.5 (high)", "Claude 4.6 Opus")
AUX = ("GPT 5.2 (high)", "DeepSeek V3.2 (high)", "Claude 4.5 Haiku (high)")
MASKS = range(16)
FREE = (0, 1, 2, 4, 8)
REST = tuple(m for m in MASKS if m not in FREE)


def read_django():
    with SOURCE.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [r for r in reader if r["group"] == "django__django"]
    if len(rows) != 231:
        raise ValueError("expected the pinned Django data")
    if any(r[col] not in {"0", "1"} for r in rows for col in EXPECTED + AUX):
        raise ValueError("nonbinary input")
    return [(int("".join(r[col] for col in EXPECTED), 2),
             tuple(int(r[col]) for col in AUX)) for r in rows]


def extensions(rows, extra, table):
    """Enumerate all possible splits by one additional system E.

    Let x[k] count rows in four-bit cell k on which E passes. For every
    mask m with at least two ones, the count of E passes with zeros in
    every position outside m is known from triples or lower marginals.
    This count equals sum(x[k] for k subset of m). After choosing only
    the five cells of weight 0 or 1, each other x[m] is therefore fixed
    by subtracting the proper-subset terms. Reject out-of-range cells.
    """
    passed = [k for k, flags in rows if flags[extra]]
    rhs = {m: sum((k | m) == m for k in passed) for m in REST}
    subsets = {m: [k for k in range(m) if (k | m) == m] for m in REST}
    for assignment in product(*(range(table[m] + 1) for m in FREE)):
        x = [0] * 16
        for m, value in zip(FREE, assignment):
            x[m] = value
        for m in REST:
            x[m] = rhs[m] - sum(x[k] for k in subsets[m])
            if not 0 <= x[m] <= table[m]:
                break
        else:
            yield tuple(x)


def joint_feasible(rows, table, x_options, y_options):
    """Can the last two auxiliary systems E and F be added together?

    Within cell k, z[k] counts joint passes of E and F. The other three
    counts are x-z, y-z and n-x-y+z. Nonnegativity gives the tight
    interval below. Every mixed triple with E, F and one leading system
    fixes how many joint passes have a zero at that bit. Those four
    counts and the grand total suffice, given the one-system splits.
    """
    paired = [k for k, (_, e, f) in rows if e and f]
    target = {b: sum((k & b) == 0 for k in paired) for b in FREE[1:]}
    for x, y in product(x_options, y_options):
        bounds = [range(max(0, a + b - n), min(a, b) + 1)
                  for a, b, n in zip(x, y, table)]
        # The final cell 1111 never enters a zero-bit constraint.
        for z in product(*bounds[:-1]):
            if len(paired) - sum(z) not in bounds[-1]:
                continue
            if all(sum(v for k, v in enumerate(z) if (k & b) == 0) == count
                   for b, count in target.items()):
                return True
    return False


def main():
    rows = read_django()
    observed = [sum(k == m for k, _ in rows) for m in MASKS]
    # Fixing the four projections onto three columns forces opposite
    # changes at each adjacent pair of cube vertices. Thus the only
    # degree of freedom is +delta at even and -delta at odd parity.
    sign = [(-1) ** m.bit_count() for m in MASKS]
    low = -min(v for v, s in zip(observed, sign) if s == 1)
    high = min(v for v, s in zip(observed, sign) if s == -1)
    result = {}
    for delta in range(low, high + 1):
        table = [v + delta * s for v, s in zip(observed, sign)]
        a, b, c = [list(extensions(rows, j, table)) for j in range(3)]
        possible = joint_feasible(rows, table, b, c)
        result[table[15]] = (len(a), len(b), len(c), possible)
    expected = {
        158: (7, 3, 1, False),
        159: (9, 9, 6, True),
        160: (0, 3, 3, True),
    }
    if result != expected:
        raise ValueError(f"unexpected auxiliary-system counts {result}")
    print("Auxiliaries in order", AUX)
    print("Django 1111 -> individual extension counts, last pair feasible")
    for joint, values in result.items():
        print(joint, values)
    # Infeasibility of any projection rules out the larger release.
    # Feasibility of separate projections alone would not establish a
    # joint solution. At 159, the actual records supply that solution.
    print("Only 159 remains compatible with all mixed triples of the eleven systems.")


if __name__ == "__main__":
    main()
