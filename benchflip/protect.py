"""Exact minimum must-keep sets for a fixed, complete binary leaderboard.

A protected row still contributes to the score. The only change is that it
cannot be omitted. This is a sensitivity diagnostic for recorded results.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from time import monotonic


@dataclass(frozen=True, slots=True)
class _Plans:
    cost: int
    count: int
    mandatory: int
    example: int
    possible: int


_EMPTY = _Plans(0, 1, 0, 0, 0)
_Vector = tuple[int, ...]
_Table = dict[_Vector, _Plans]
_MAX_SECONDS = 8.0
_MAX_TRANSITIONS = 1_500_000
_MAX_COORDINATES = 12_000_000
_MAX_RELEVANT_ROWS = 12_000


class _Limit(Exception):
    pass


def _merge(table: _Table, key: _Vector, candidate: _Plans, limit: int) -> None:
    """Each distinct path specifies a different set of protected row IDs."""
    old = table.get(key)
    if old is None and len(table) >= limit:
        raise _Limit("state limit")
    if old is None or candidate.cost < old.cost:
        table[key] = candidate
    elif candidate.cost == old.cost:
        table[key] = _Plans(
            old.cost,
            old.count + candidate.count,
            old.mandatory & candidate.mandatory,
            min(old.example, candidate.example),
            old.possible | candidate.possible,
        )


def _check(
    tasks: list[str], groups: list[str], differences: dict[str, list[int]],
    budget: int, cap: int | None, ties_fail: bool, max_states: int,
) -> None:
    n = len(tasks)
    if len(groups) != n or not all(isinstance(g, str) and g.strip() for g in groups):
        raise ValueError("each task requires a nonempty group")
    if not all(isinstance(t, str) and t.strip() for t in tasks) or len(set(tasks)) != n:
        raise ValueError("task IDs must be unique nonempty strings")
    if type(budget) is not int or not 0 <= budget < n:
        raise ValueError("budget must be an integer in [0, number of tasks)")
    if cap is not None and (type(cap) is not int or cap < 0):
        raise ValueError("cap must be a nonnegative integer or None")
    if type(ties_fail) is not bool or type(max_states) is not int or max_states < 1:
        raise ValueError("ties_fail must be boolean and max_states a positive integer")
    if not differences:
        raise ValueError("at least one challenger is required")
    for name, vector in differences.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("challenger names must be nonempty strings")
        if len(vector) != n or any(type(v) is not int or v not in (-1, 0, 1) for v in vector):
            raise ValueError("expected one integer difference in {-1, 0, 1} per task")
        if sum(vector) <= 0:
            raise ValueError("the baseline leader must be unique")


def protect(
    tasks: list[str],
    groups: list[str],
    differences: dict[str, list[int]],
    budget: int,
    cap: int | None = None,
    ties_fail: bool = False,
    max_states: int = 50_000,
) -> dict:
    """Find all minimum protections in compressed form, or abstain at limits.

    Each vector is leader minus challenger. An omission set may contain up to
    budget rows and at most cap rows in each disjoint group. For opponent j
    with margin m_j, the permissible loss is m_j (or m_j - 1 if ties fail).
    Its worst loss is min(budget, sum_g min(cap, unlocked +1 rows in g)).
    An opponent with permissible loss >= budget can therefore be ignored.

    The local state stores capped counts of unlocked +1 rows by opponent.
    Sum these vectors across groups and discard any coordinate exceeding its
    permissible loss. Future costs depend only on this state. Each state keeps
    its least cost, multiplicity, intersection, a representative and union.
    No state is discarded merely because a different state has equal cost.
    Complexity can be exponential in the number of active challengers.
    """
    _check(tasks, groups, differences, budget, cap, ties_fail, max_states)
    group_limit = budget if cap is None else min(cap, budget)
    try:
        result, labels = _solve(tasks, groups, differences, budget, group_limit,
                                ties_fail, max_states)
    except _Limit as exc:
        return dict(status="limit", reason=str(exc), minimum=None, count=None,
                    mandatory=None, example=None, possible=None)

    def names(mask: int) -> list[str]:
        return [t for i, t in enumerate(labels) if mask & (1 << i)]

    return dict(status="exact", minimum=result.cost, count=result.count,
                mandatory=names(result.mandatory), example=names(result.example),
                possible=names(result.possible))


def _solve(tasks, groups, differences, budget, cap, ties_fail, max_states):
    deadline = monotonic() + _MAX_SECONDS
    if not cap:
        return _EMPTY, []
    rivals = []
    margins = []
    for name, vector in sorted(differences.items()):
        allowance = sum(vector) - int(ties_fail)
        if allowance >= budget:
            continue
        counts = Counter(g for g, d in zip(groups, vector) if d == 1)
        if sum(min(cap, a) for a in counts.values()) <= allowance:
            continue
        rivals.append(name)
        margins.append(allowance)
    if not rivals:
        return _EMPTY, []

    # Pool groups if the local cap cannot bind before the global budget.
    # Rows with no +1 against an active opponent cannot occur in a minimum.
    width = len(rivals)
    if width * len(tasks) > _MAX_COORDINATES:
        raise _Limit("input work limit")
    labels = []
    parts = defaultdict(list)
    for i in sorted(range(len(tasks)), key=tasks.__getitem__):
        gains = tuple(int(differences[name][i] == 1) for name in rivals)
        if any(gains):
            if len(labels) >= _MAX_RELEVANT_ROWS:
                raise _Limit("relevant row limit")
            group = groups[i] if cap < budget else ""
            parts[group].append((len(labels), gains))
            labels.append(tasks[i])

    # A transition is a new partial lock set or a pair of disjoint subplans.
    # Bound work separately from the state count to cover dense convolutions.
    limit = min(max_states, 48_000_000 // (256 + 16 * width + len(labels)))
    remaining = min(_MAX_TRANSITIONS, _MAX_COORDINATES // width)

    def charge(n):
        nonlocal remaining
        remaining -= n
        if remaining < 0:
            raise _Limit("transition limit")
        if monotonic() > deadline:
            raise _Limit("time limit")

    zero = (0,) * width
    combined = {zero: _EMPTY}
    for rows in parts.values():
        local = {zero: _EMPTY}
        for index, gains in rows:
            charge(2 * len(local))
            bit = 1 << index
            nxt = {}
            for losses, p in local.items():
                unlocked = tuple(min(cap, a + b) for a, b in zip(losses, gains))
                if all(a <= b for a, b in zip(unlocked, margins)):
                    _merge(nxt, unlocked, p, limit)
                locked = _Plans(p.cost + 1, p.count, p.mandatory | bit,
                                p.example | bit, p.possible | bit)
                _merge(nxt, losses, locked, limit)
            local = nxt

        nxt = {}
        for a, p in combined.items():
            charge(len(local))
            for b, q in local.items():
                total = tuple(x + y for x, y in zip(a, b))
                if all(x <= y for x, y in zip(total, margins)):
                    joint = _Plans(p.cost + q.cost, p.count * q.count,
                                   p.mandatory | q.mandatory, p.example | q.example,
                                   p.possible | q.possible)
                    _merge(nxt, total, joint, limit)
        combined = nxt

    optimum = {}
    for p in combined.values():
        _merge(optimum, zero, p, limit)
    return optimum[zero], labels
