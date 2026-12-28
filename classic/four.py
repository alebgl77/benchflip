"""Count optimal single-slot switches for the top four columns of a binary table."""
import argparse
import json
from collections import Counter, defaultdict
from math import comb, prod
from pathlib import Path

from audit import check, counts, read_csv, validate
from solve import load, project

PIVOTS = ('1000', '0100', '0010', '0001')
FIXED = ('1000', '1100', '1010', '1110')


def bound(data, grouped=True):
    """Count every top-four construction attaining the score bound, or abstain.

    Each construction specifies the four tasks in winner order plus an unordered
    set of fixed exclusions. Multiple constructions may share the same core.
    """
    validate(data)
    scores = counts(data)
    check(len(scores) >= 4, 'at least four systems are required')
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    top = order[:4]
    a, b, c, d = (scores[i] for i in top)
    fifth = scores[order[4]] if len(order) > 4 else -1
    check(fifth < d, 'tie at the fourth-place boundary, this counter abstains')
    n = len(data['tickets'])
    outside = a - d + 4
    answer = dict(systems=[data['systems'][i]['name'] for i in top],
                  upper_bound=n-outside, grouped=grouped, constructions=0,
                  status='bound_not_reached')
    if d == 0 or outside > n:
        return answer
    rows = defaultdict(list)
    options = defaultdict(lambda: defaultdict(list))
    for task, bits in sorted(data['tickets'].items()):
        pattern = ''.join(bits[i] for i in top)
        rows[pattern].append(task)
        if pattern in PIVOTS:
            options[project(task) if grouped else '*'][pattern].append(task)

    # Reserve one pivot per winner. The extra a-d exclusions must all
    # pass A, fail D and lose b-d and c-d successes for B and C.
    g, x, y = a-d, b-d, c-d
    capacity = Counter({p: len(rows[p]) - int(p == '1000') for p in FIXED})
    ways = 0
    example = None
    for joint in range(max(0, x+y-g), min(x, y)+1):
        need = dict(zip(FIXED, (g-x-y+joint, x-joint, y-joint, joint)))
        if any(need[p] > capacity[p] for p in FIXED):
            continue
        ways += prod(comb(capacity[p], need[p]) for p in FIXED)
        if example is None:
            example = need
    groups = {group: prod(len(opts[p]) for p in PIVOTS)
              for group, opts in options.items() if all(opts.get(p) for p in PIVOTS)}
    if not ways or not groups:
        return answer

    group = min(groups)
    pivot = [options[group][p][0] for p in PIVOTS]
    fixed = [t for p in FIXED for t in [k for k in rows[p] if k != pivot[0]][:example[p]]]
    removed = set(pivot + fixed)
    check(len(removed) == outside, 'omission count')
    core = counts(data, removed)
    check(all(core[i] == d-1 for i in top) and max(core) == d-1, 'invalid tie')
    for t, i in zip(pivot, top):
        variant = counts(data, removed - {t})
        check(variant[i] == d == max(variant) and variant.count(d) == 1, 'invalid pivot')
    answer.update(status='certified', maximum_core=n-outside, panel_size=n-outside+1,
                  tie=d-1, choices_by_group=groups, fixed_sets_per_choice=ways,
                  constructions=ways*sum(groups.values()), example=dict(fixed=fixed, pivots=pivot),
                  scope='any_four' if fifth < a-outside or len(scores) == 4 else 'top_four')
    return answer


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--csv', type=Path, help='binary matrix with header task,A,B,C,D,...')
    cli.add_argument('--any-group', action='store_true', help='allow pivots from different projects')
    args = cli.parse_args()
    data = read_csv(args.csv) if args.csv else load('Verified')
    print(json.dumps(bound(data, not args.any_group), indent=2))
