"""Find witnesses against lossless replacement in recorded system-by-task tables."""
from collections import defaultdict
from itertools import permutations
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent

def load(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf8"))

def project(task):
    return task.rsplit("-", 1)[0]

def low_indices(bits):
    while bits:
        edge = bits & -bits
        yield edge.bit_length()-1
        bits ^= edge

def partition(tickets):
    buckets = defaultdict(list)
    for t, p in sorted(tickets.items()):
        if set(p) == {'0','1'}:
            buckets[p].append(t)
    return dict(buckets)

def matrix(buckets):
    """Each directed pair needs a task with a success for i and a miss for j."""
    patterns = list(buckets)
    n = len(patterns[0])
    pairs = list(permutations(range(n), 2))
    def witnesses(i, j):
        return sum(1 << r for r,p in enumerate(patterns) if p[i]=='1' and p[j]=='0')
    rows = sorted((witnesses(*ij),ij) for ij in pairs)
    rows.sort(key=lambda t: t[0].bit_count())
    return rows

def search(buckets, limit, report):
    """Exhaust all covers of the minimum size when limit is the first feasible size.

    Take a required pair and branch on the earliest chosen witness for it.
    Earlier options are excluded in later branches, so no combination is repeated.
    A final ticket must lie in the intersection of all remaining witness sets.
    """
    patterns = list(buckets)
    rows = matrix(buckets)
    choices = [r[0] for r in rows]
    covers = [sum(1<<j for j, c in enumerate(choices) if c>>i & 1)
              for i in range(len(patterns))]
    if any(x==0 for x in choices):
        raise ValueError('a direction has no witness in the full data')
    def visit(required, available, path, depth):
        report[depth] += 1
        if not required:
            yield tuple(patterns[i] for i in path)
            return
        if depth == 0:
            return
        if depth == 1:
            for j in low_indices(required):
                available &= choices[j]
                if not available:
                    return
            for i in low_indices(available):
                yield tuple(patterns[h] for h in (*path,i))
            return
        first = (required & -required).bit_length()-1
        candidates = choices[first] & available
        for i in low_indices(candidates):
            available ^= 1<<i
            yield from visit(required & ~covers[i], available, (*path,i), depth-1)
    yield from visit((1<<len(rows))-1, (1<<len(patterns))-1, (), limit)
