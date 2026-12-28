"""Exploratory count bounds, added after both main analyses. Binary gap one only."""
from collections import Counter
import json
from itertools import combinations
from pathlib import Path
import sys
from independent import agent_data


def coefficient(vector, degree):
    """Coefficient of z**degree in the product of (1 + x_g*z)."""
    if degree > len(vector):
        return 0
    c = [1] + [0] * degree
    for i, x in enumerate(vector, 1):
        for k in range(min(i, degree), 0, -1):
            c[k] += x * c[k-1]
    return c[degree]


def bounds(groups):
    """Triples of group size, initial leader passes and rival passes."""
    groups = list(groups)
    if not groups or any(type(x) is not int for row in groups for x in row):
        raise ValueError('expected integer counts')
    if not all(n > 0 and 0 <= a <= n and 0 <= b <= n for n, a, b in groups):
        raise ValueError('invalid group totals')
    k = sum(a - b for _, a, b in groups) + 1
    if k < 2:
        raise ValueError('need a strict lead')
    if k >= sum(n for n, _, _ in groups):
        return (0, 0)
    return (coefficient([max(0, a-b) for _, a, b in groups], k),
            coefficient([min(a, n-b) for n, a, b in groups], k))


def measure(folder):
    aggregate = Counter()
    for name, models, rows, excluded in agent_data(folder):
        groups = [rows[k::10] for k in range(10)]
        scores = list(map(sum, zip(*rows)))
        totals = Counter()
        for i, j in combinations(range(len(models)), 2):
            if abs(scores[i] - scores[j]) != 1:
                continue
            if scores[i] < scores[j]:
                i, j = j, i
            counts = [(len(g), sum(r[i] for r in g), sum(r[j] for r in g)) for g in groups]
            lo, hi = bounds(counts)
            wins = [sum(r[i] > r[j] for r in g) for g in groups]
            observed = sum(a * b for a, b in combinations(wins, 2))
            if not lo <= observed <= hi:
                raise ValueError('incompatible witness count')
            totals.update(one=1, open=int(lo == 0 < hi), fixed_zero=int(hi == 0),
                          fixed_positive=int(lo == hi and lo > 0),
                          known_positive_uncertain_count=int(0 < lo < hi),
                          actual_positive=int(observed > 0), witnesses=observed)
        aggregate.update(totals)
        yield name, dict(totals)
    yield 'total', dict(aggregate)


if __name__ == '__main__':
    print(json.dumps(dict(measure(Path(sys.argv[1]))), sort_keys=True, indent=2))
