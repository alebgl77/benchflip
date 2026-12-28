"""Recompute the two retrospective, isolated-pair disclosure sweeps offline.

Uses the Python standard library only. Reads the packaged examples and writes
JSON to stdout. No task IDs, model outputs or group-specific answers are emitted.
"""
import csv
import json
from itertools import combinations
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"

POLICY = {
    "comparison": "Each unordered pair alone, zero-based system indices in file order.",
    "input": "Same aligned binary cases. Published group sizes and success totals per system.",
    "budget": "K = full score gap + 1. Omit at most K common rows, at most one per group.",
    "event": "Strictly overtake the original leader, leaving at least one row.",
    "skip": "Baseline ties and K >= row count. No queries or verdicts counted on skips.",
    "query": "Does this group have a case passed by the leader and missed by the rival?",
    "order": "Unresolved groups by decreasing size, then first appearance in the input.",
    "hindsight": "Fewest truthful answers needed to force this verdict, choosing groups after seeing outcomes.",
    "worst": "Maximum answers needed over all completions of the stated group totals.",
    "units": "One Boolean answer per query. Excludes the released totals and communication metadata.",
    "determined": "Cells forced by uniform group margins, assuming known group membership. No privacy guarantee.",
}


def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader, [])
        if (header[:2] != ["task", "group"] or len(header) != 13
                or len(set(header)) != len(header) or not all(header)):
            raise ValueError("Expected task, group, then eleven distinct system names")
        groups, seen = {}, set()
        for row in reader:
            if (len(row) != len(header) or not row[0] or not row[1]
                    or row[0] in seen or not set(row[2:]) <= {"0", "1"}):
                raise ValueError(f"Invalid row at line {reader.line_num}")
            seen.add(row[0])
            groups.setdefault(row[1], []).append(tuple(map(int, row[2:])))
    if not seen:
        raise ValueError("Empty benchmark")
    # Stable sort retains insertion order for equal sizes.
    return header[2:], sorted(groups.values(), key=len, reverse=True)


def compare(pair, totals, groups, margins, n):
    i, j = pair
    if totals[i] == totals[j]:
        return {"pair": pair, "skip": "tie"}
    winner, other = (i, j) if totals[i] > totals[j] else (j, i)
    k = totals[winner] - totals[other] + 1
    record = {"pair": pair, "leader": winner, "k": k}
    if k >= n:
        return dict(record, skip="impossible")

    # A strictly positive net change of k requires all k omitted rows to
    # contribute one point in the rival's favor, from k distinct groups.
    certainly_yes = 0
    unknown = []
    for group, counts in zip(groups, margins):
        if counts[winner] > counts[other]:
            certainly_yes += 1
        elif counts[winner] and counts[other] < len(group):
            # With the given totals, the leader's successes may be nested in
            # the rival's, or one can be assigned to a row the rival missed.
            unknown.append(group)
    low = certainly_yes
    high = low + len(unknown)
    prior = "vulnerable" if low >= k else "stable" if high < k else "undetermined"

    # Independent full-table answer. Exact totals yield the same pairwise
    # event regardless of any outcomes of the other nine systems.
    available = sum(any(r[winner] > r[other] for r in group) for group in groups)
    vulnerable = available >= k
    if not low <= available <= high:
        raise ArithmeticError("Observed answer outside feasible bounds")

    yes = no = 0
    for group in unknown:
        if low + yes >= k or high - no < k:
            break
        if any(r[winner] > r[other] for r in group):
            yes += 1
        else:
            no += 1

    if (low + yes >= k) != vulnerable or (high - no < k) == vulnerable:
        raise ArithmeticError("Stopping rule disagrees with item-level truth")
    # For a nonconstant threshold of m unconstrained bits, an adversary
    # can leave the result undecided until the last bit on every order.
    worst = len(unknown) if prior == "undetermined" else 0
    best = max(0, k - low if vulnerable else high - k + 1)
    if not best <= yes + no <= worst:
        raise ArithmeticError("Invalid information budget")
    return dict(record, lower=low, upper=high, prior=prior,
                truth="vulnerable" if vulnerable else "stable",
                actual=yes + no, zero_bits=no, hindsight=best, worst=worst)


def sweep(name, expected_rows):
    systems, groups = read_table(EXAMPLES / (name + ".csv"))
    n = sum(map(len, groups))
    if n != expected_rows:
        raise ValueError(f"Unexpected number of rows for {name}")
    margins = [tuple(map(sum, zip(*group))) for group in groups]
    totals = tuple(map(sum, zip(*margins)))
    forced = [sum(v in (0, len(group)) for v in margin)
              for group, margin in zip(groups, margins)]
    pairs = [compare(pair, totals, groups, margins, n)
             for pair in combinations(range(len(systems)), 2)]
    valid = [p for p in pairs if "skip" not in p]
    uncertain = [p for p in valid if p["prior"] == "undetermined"]
    # Isolate automatic stability from the capacity bound alone. A gap that
    # exceeds available groups gives no evidence about the value of marginals.
    capacity_only = sum(p["k"] > len(groups) for p in valid)
    counts = {
        "pairs": len(pairs),
        "ties": sum(p.get("skip") == "tie" for p in pairs),
        "impossible": sum(p.get("skip") == "impossible" for p in pairs),
        "eligible": len(valid),
        "stable_by_group_count_alone": capacity_only,
        "eligible_within_group_capacity": len(valid) - capacity_only,
        "zero_queries_within_group_capacity": len(valid) - capacity_only - len(uncertain),
        "zero_queries": sum(p["actual"] == 0 for p in valid),
        "unresolved": len(uncertain),
        "query_answers_equal_zero": sum(p["zero_bits"] for p in valid),
        "prior": {x: sum(p["prior"] == x for p in valid)
                  for x in ("stable", "vulnerable", "undetermined")},
        "truth": {x: sum(p["truth"] == x for p in valid)
                  for x in ("stable", "vulnerable")},
        "cost": {x: {"sum": sum(p[x] for p in valid),
                     "max": max((p[x] for p in valid), default=0)}
                 for x in ("actual", "hindsight", "worst")},
    }
    exposure = {
        "groups": len(groups),
        "singletons": sum(len(g) == 1 for g in groups),
        "outcomes": n * len(systems),
        "determined_outcomes": sum(len(g) * c for g, c in zip(groups, forced)),
        "fully_determined_rows": sum(len(g) for g, c in zip(groups, forced)
                                     if c == len(systems)),
    }
    return dict(rows=n, systems=systems, exposure=exposure, summary=counts, pairs=pairs)


if __name__ == "__main__":
    print(json.dumps({"assumptions": POLICY, "verified": sweep("verified", 500),
                      "multilingual": sweep("multilingual", 300)},
                     indent=2, sort_keys=True))
