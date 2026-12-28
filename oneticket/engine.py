"""Exact row-deletion sensitivity, with a common additive score per system."""
from collections import Counter
from itertools import combinations
from math import comb

from . import __version__
from .protect import protect
from .table import require


def _rank(names, totals, direction):
    return sorted(range(len(names)), key=lambda i: (-direction*totals[i], names[i]))


def _prefix(diffs, tasks, groups, cap, budget, ties_fail):
    # The best r deletions take prefixes in each group. Merge these prefixes
    # by descending gain, stopping before every task would be removed.
    ordered = sorted((i for i, d in enumerate(diffs) if d > 0),
                     key=lambda i: (-diffs[i], tasks[i]))
    margin = sum(diffs)
    gain = worst = 0
    used = Counter()
    prefix = []
    witness = None
    for i in ordered:
        if len(prefix) == len(tasks)-1:
            break
        g = groups[i]
        if cap is not None and used[g] >= cap:
            continue
        used[g] += 1
        prefix.append(i)
        gain += diffs[i]
        if len(prefix) <= budget:
            worst = gain
        if witness is None and (gain > margin or (ties_fail and gain == margin)):
            witness = prefix.copy()
        if witness is not None and len(prefix) >= budget:
            break
    return witness, margin-worst


def _graded_protection(table, diff, budget, cap, ties_fail, limit=150000):
    """Exact exhaustive fallback for small graded instances."""
    n = len(table.tasks)
    active = [(row, sum(row)) for row in diff.values()]
    if budget == 0 or cap == 0:
        return dict(status="exact", minimum=0, count=1, mandatory=[], example=[], possible=[])
    blocked = dict(status="limit", reason="graded enumeration budget",
                   minimum=None, count=None, mandatory=None, example=None, possible=None)
    work = 0
    bad = []
    for row, gap in active:
        ids = [i for i, d in enumerate(row) if d > 0]
        if sum(sorted((row[i] for i in ids), reverse=True)[:budget]) < gap + int(not ties_fail):
            continue
        for r in range(1, min(len(ids), budget)+1):
            work += comb(len(ids), r)*r
            if work > limit:
                return blocked
            for subset in combinations(ids, r):
                if cap is not None and max(Counter(table.groups[i] for i in subset).values()) > cap:
                    continue
                gains = [row[i] for i in subset]
                loss = sum(gains)
                threshold = gap + int(not ties_fail)
                if loss >= threshold > loss-min(gains):
                    bad.append(frozenset(subset))
    options = sorted(set().union(*bad), key=table.tasks.__getitem__)
    for r in range(len(options)+1):
        work += comb(len(options), r)*max(1, len(bad))*max(r, 1)
        if work > limit:
            return blocked
        count = 0
        always, ever = set(options), set()
        for chosen in combinations(options, r):
            if all(not s.isdisjoint(chosen) for s in bad):
                if not count:
                    example = chosen
                count += 1
                always.intersection_update(chosen)
                ever.update(chosen)
        if count:
            def labels(items):
                return sorted(table.tasks[i] for i in items)
            return dict(status="exact", minimum=r, count=count, mandatory=labels(always),
                        example=labels(example), possible=labels(ever))
    raise RuntimeError("no protection despite all witnesses being nonempty")


def audit(table, *, budget=1, cap=None, lower=False, ties_fail=False, locks=False):
    """A strict overtake need not result in a unique new winner."""
    n = len(table.tasks)
    require(type(budget) is int and 0 <= budget < n, "budget must be in [0, rows-1]")
    require(cap is None or (type(cap) is int and cap >= 0), "invalid group cap")
    require(all(type(x) is bool for x in (lower, ties_fail, locks)), "flags must be boolean")
    direction = -1 if lower else 1
    totals = [sum(col) for col in table.columns]
    order = _rank(table.names, totals, direction)
    first = order[0]
    leaders = [table.names[i] for i in order if totals[i] == totals[first]]
    result = dict(version=__version__, sha256=table.digest, rows=n, groups=len(set(table.groups)),
                  scale=table.scale, binary=table.binary, leaders=leaders,
                  parameters=dict(budget=budget, cap=cap, lower=lower,
                                  ties_fail=ties_fail, locks=locks),
                  totals={table.names[i]: totals[i] for i in order})
    if len(leaders) != 1:
        return dict(result, status="baseline_tie", minimum=None, stable=None)
    best = None
    opponents = {}
    difference = {}
    for j in order[1:]:
        deltas = [direction*(x-y) for x, y in zip(table.columns[first], table.columns[j])]
        name = table.names[j]
        witness, slack = _prefix(deltas, table.tasks, table.groups, cap, budget, ties_fail)
        if locks:
            difference[name] = deltas
        ids = None if witness is None else [table.tasks[i] for i in witness]
        minimum = None if witness is None else len(witness)
        opponents[name] = dict(gap=sum(deltas), worst_remaining_gap=slack,
                               minimum=minimum, witness=ids)
        if witness is not None and (best is None or len(witness) < len(best)):
            best = witness
    minimum = len(best) if best is not None else None
    stable = minimum is None or minimum > budget
    result.update(status="exact", minimum=minimum, stable=stable, opponents=opponents)
    if best is not None:
        after = [total-sum(col[i] for i in best) for col, total in zip(table.columns, totals)]
        high = max(direction*v for v in after)
        result.update(witness=[table.tasks[i] for i in best],
                      remaining_totals=dict(zip(table.names, after)),
                      remaining_leaders=sorted(table.names[i] for i, v in enumerate(after)
                                               if direction*v == high))
    if locks:
        if table.binary:
            vectors = {key: [v//table.scale for v in row] for key, row in difference.items()}
            p = protect(list(table.tasks), list(table.groups), vectors, budget, cap, ties_fail)
        elif stable:
            p = dict(status="exact", minimum=0, count=1, mandatory=[], example=[], possible=[])
        else:
            p = _graded_protection(table, difference, budget, cap, ties_fail)
        result["protection"] = p
    return result
