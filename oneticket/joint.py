"""Sharp identification from anonymous three-way histograms of four binary systems.

Patterns are in descending full-score order, first system most significant.
The four one-hot patterns are 8, 4, 2 and 1. All counts use integer arithmetic.
"""
from collections import defaultdict
from itertools import product
from math import comb, prod

from .table import label, require

PIVOTS = (8, 4, 2, 1)
SIGNS = tuple((-1)**p.bit_count() for p in range(16))
FORMAT = "one-ticket/triples-v1"
MAX_ROWS = 6000


def project(h):
    """Four length-8 arrays. Delete columns from left to right, in turn."""
    return [[h[p]+h[p | bit] for p in range(16) if not p & bit] for bit in PIVOTS]


def _patterns(table, indices=None, pooled=False):
    require(table.binary, "joint audit requires binary scores with 1 = success")
    if indices is None:
        indices = list(range(len(table.names)))
    require(len(indices) >= 4 and all(type(i) is int and 0 <= i < len(table.names) for i in indices)
            and len(set(indices)) == len(indices), "need at least four distinct valid system indices")
    require(len(table.tasks) <= MAX_ROWS, f"joint mode is limited to {MAX_ROWS} rows")
    order = sorted(indices, key=lambda i: (-sum(table.columns[i]), i))
    totals = [sum(table.columns[i])//table.scale for i in order]
    if len(order) > 4:
        require(totals[3] > totals[4], "tie across the top-four boundary, select four explicitly")
    rows = defaultdict(lambda: defaultdict(list))
    for i, task in enumerate(table.tasks):
        p = sum(bit for j, bit in zip(order, PIVOTS) if table.columns[j][i])
        rows["all" if pooled else table.groups[i]][p].append(task)
    return rows, order, totals


def release(table, reveal=(), indices=None, pooled=False):
    """Produce a release that deliberately omits task identities and four-way cells."""
    rows, order, totals = _patterns(table, indices, pooled)
    require(set(reveal) <= rows.keys(), "unknown disclosure group")
    groups = {}
    for g in sorted(rows):
        hist = [len(rows[g][p]) for p in range(16)]
        groups[g] = {"omit": project(hist)}
        if g in reveal:
            groups[g]["all_pass"] = hist[15]
    return dict(format=FORMAT, systems=[table.names[i] for i in order[:4]],
                outside_max=totals[4] if len(order)>4 else None, groups=groups)


def _family(obj):
    """Propagate from cell 0000=0, then shift to the first nonnegative table."""
    require(isinstance(obj, dict) and set(obj) in ({"omit"}, {"omit","all_pass"}),
            "group must have omit and optionally all_pass")
    margins = obj["omit"]
    require(isinstance(margins, list) and len(margins) == 4 and
            all(isinstance(r, list) and len(r) == 8 and
                all(type(n) is int and 0 <= n <= MAX_ROWS for n in r) for r in margins),
            "expected four histograms of eight nonnegative integers")
    require(sum(margins[0]) > 0, "empty group")
    h = [0]*16
    for p in range(1,16):
        bit = p & -p
        index = (p//(2*bit))*bit + (p % bit)
        h[p] = margins[PIVOTS.index(bit)][index] - h[p ^ bit]
    require(project(h) == margins, "inconsistent triple histograms")
    lo = -min(h[i] for i in range(16) if SIGNS[i] == 1)
    hi = min(h[i] for i in range(16) if SIGNS[i] == -1)
    if "all_pass" in obj:
        v = obj["all_pass"]
        require(type(v) is int and lo <= v-h[15] <= hi, "incompatible all_pass disclosure")
        lo = hi = v-h[15]
    require(lo <= hi, "no nonnegative joint table")
    return tuple(v + s*lo for v,s in zip(h,SIGNS)), hi-lo


def _shift(h, offset):
    return tuple(v + s*offset for v,s in zip(h,SIGNS))


def _fixed(h, totals):
    """Disjoint pivot groups each admit this many choices of extra exclusions."""
    a,b,c,d = totals[:4]
    if d == 0 or any(h[i] == 0 for i in PIVOTS):
        return
    gap, x, y = a-d, b-d, c-d
    for joint in range(max(0,x+y-gap, x-h[12], y-h[10]),
                       min(x,y,h[14], h[8]-1-gap+x+y)+1):
        need = {8:gap-x-y+joint, 12:x-joint, 10:y-joint, 14:joint}
        ways = prod(comb(h[p] - int(p == 8), need[p]) for p in need)
        yield need, ways


def _pivot_count(h):
    return prod(h[i] for i in PIVOTS)


def _hist_sum(bases):
    return tuple(map(sum, zip(*bases)))


def identify(obj):
    """Map the entire compatible family to sharp counts at the score ceiling.

    At most 4096 count tables are listed. Larger families use a dynamic program
    over the sum of offsets, retaining the least and greatest pivot multiplicity.
    """
    require(isinstance(obj,dict) and set(obj)=={"format","systems","outside_max","groups"}
            and obj["format"] == FORMAT, "invalid triple release format")
    systems = obj["systems"]
    require(isinstance(systems,list) and len(systems)==4 and len(set(map(label, systems)))==4,
            "expected four distinct system labels")
    groups = obj["groups"]
    require(isinstance(groups,dict) and 0 < len(groups) <= MAX_ROWS, "invalid group count")
    families = {label(g): _family(z) for g,z in groups.items()}
    base = _hist_sum(h for h,_ in families.values())
    n = sum(base)
    require(n <= MAX_ROWS, "too many tasks for joint audit")
    totals = [sum(c for i,c in enumerate(base) if i & b) for b in PIVOTS]
    require(totals == sorted(totals,reverse=True), "expected descending system order")
    outsider = obj["outside_max"]
    require(outsider is None or (type(outsider) is int and 0 <= outsider < totals[3]),
            "invalid fifth score or tied boundary")
    ceiling = n-(totals[0]-totals[3]+4)
    moving = {g:(h,w) for g,(h,w) in families.items() if w}
    fixed = sum(_pivot_count(h) for h,w in families.values() if not w)
    size = prod(w+1 for _,w in moving.values())
    choices = [[_pivot_count(_shift(h,x)) for x in range(w+1)] for h,w in moving.values()]
    factors = [sum(m for _,m in _fixed(_shift(base,z),totals))
               for z in range(1+sum(w for _,w in moving.values()))]
    examples = None
    support = None
    if size <= 4096:
        counts = set()
        examples = [] if size <= 32 else None
        for offsets in product(*(range(len(a)) for a in choices)):
            pivots = fixed+sum(a[j] for a,j in zip(choices,offsets))
            count = pivots*factors[sum(offsets)]
            counts.add(count)
            if examples is not None:
                reveal = {g:h[15]+x for (g,(h,_)),x in zip(moving.items(),offsets)}
                examples.append(dict(all_pass=reveal, constructions=count))
        support = sorted(counts)
        low, high = support[0], support[-1]
    else:
        low,high = _endpoints(choices, fixed, factors)
    return dict(format=FORMAT, systems=systems, rows=n, totals=totals,
                core_ceiling=ceiling if ceiling >= 0 and totals[3] else None,
                scope="any_four" if outsider is None or outsider < totals[3]-4 else "top_four",
                compatible_histograms=size,
                unresolved_all_pass={g:[h[15],h[15]+w] for g,(h,w) in moving.items()},
                minimum=low, maximum=high, identified=(low==high),
                possible_counts=support, scenarios=examples)


def _endpoints(choices, fixed, factors):
    states = [(fixed, fixed)]
    for row in choices:
        nxt = [(None,None)]*(len(states)+len(row)-1)
        for j, (mi,ma) in enumerate(states):
            for x, val in enumerate(row):
                a,b = nxt[j+x]
                nxt[j+x] = (mi+val if a is None else min(a,mi+val),
                            ma+val if b is None else max(b,ma+val))
        states = nxt
    return (min(m*v[0] for m,v in zip(factors,states)),
            max(m*v[1] for m,v in zip(factors,states)))


def observed(table):
    """Exhibit one switch from the source table, checked against every system."""
    rows, order, totals = _patterns(table)
    pool = defaultdict(list)
    choices = 0
    picks = None
    for g, buckets in sorted(rows.items()):
        for p, tasks in buckets.items():
            pool[p].extend(tasks)
        cnt = prod(len(buckets[p]) for p in PIVOTS)
        choices += cnt
        if cnt and picks is None:
            picks = [min(buckets[p]) for p in PIVOTS]
    ways = 0
    example = None
    h = [len(pool[p]) for p in range(16)]
    if choices:
        for need, count in _fixed(h, totals):
            ways += count
            if example is not None:
                continue
            fixed = [k for p, r in need.items() for k in sorted(set(pool[p])-set(picks))[:r]]
            omitted = set(fixed+picks)
            idx = [i for i,t in enumerate(table.tasks) if t in omitted]
            core = [(sum(col)-sum(col[i] for i in idx))//table.scale for col in table.columns]
            for winner, task in zip(order, picks):
                i = table.tasks.index(task)
                scores = [x + col[i]//table.scale for x,col in zip(core,table.columns)]
                require(scores.count(max(scores)) == 1 and scores[winner] == max(scores),
                        "internal error in switch witness")
            require(len(omitted) == totals[0]-totals[3]+4, "incorrect witness size")
            example = dict(pivots=picks, fixed=fixed, common_score=totals[3]-1,
                           core_size=len(table.tasks)-len(idx))
    return dict(constructions=choices*ways, pivot_sets=choices,
                fixed_sets_per_pivot=ways, example=example)
