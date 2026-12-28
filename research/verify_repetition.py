"""Check all ten DP endpoint pairs by exhaustive enumeration of latent tables."""
from itertools import product
from math import comb, prod
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
BITS = (8,4,2,1)


def explicit(cells):
    totals = [sum(v for k,v in enumerate(cells) if k&b) for b in BITS]
    order = sorted(BITS,key=lambda b:-totals[BITS.index(b)])
    rows = []
    for k in range(16):
        j = sum(new for old,new in zip(order,BITS) if k & old)
        rows.append((j,cells[k]))
    return [n for _,n in sorted(rows)]


def fixed_sets(counts):
    totals = [sum(v for j,v in enumerate(counts) if j&b) for b in BITS]
    a,b,c,d = totals
    # Choose rows of type 1000 first. This fixes the number of 1110s.
    ways = 0
    for solo in range(counts[8]):
        joint = solo+(b-d)+(c-d)-(a-d)
        left,right = b-d-joint,c-d-joint
        if min(joint,left,right) >= 0:
            ways += (comb(counts[8]-1,solo)*comb(counts[14],joint)*
                     comb(counts[12],left)*comb(counts[10],right))
    return ways


def verify(groups):
    overall = list(map(sum,zip(*groups)))
    # Only the sum of parity offsets enters the fixed-row calculation.
    sign = [1 if bin(k).count("1")%2==0 else -1 for k in range(16)]
    choices = []
    for h in groups:
        lo = -min(v for v,s in zip(h,sign) if s==1)
        hi = min(v for v,s in zip(h,sign) if s==-1)
        choices.append([(j,prod(h[b]-j for b in BITS)) for j in range(lo,hi+1)])
    factors, extrema, observed = {}, [], None
    for path in product(*choices):
        offset = sum(x for x,_ in path)
        if offset not in factors:
            factors[offset] = fixed_sets(explicit([v+s*offset for v,s in zip(overall,sign)]))
        value = sum(z for _,z in path)*factors[offset]
        if all(not x for x,_ in path):
            observed = value
        extrema.append(value)
    return len(extrema),min(extrema),observed,max(extrema)


if __name__ == "__main__":
    raw = json.loads((ROOT/"domain_counts.json").read_bytes())["runs"]
    results = json.loads((ROOT/"repetition.json").read_bytes())
    checked = 0
    for row in results:
        actual = verify(list(raw[str(row["trial"])].values()))
        expected = tuple(row[k] for k in ("compatible","minimum","observed","maximum"))
        if actual != expected:
            raise ValueError(row["trial"])
        checked += actual[0]
    print(checked,"compatible count tables enumerated. All endpoints and observed counts agree.")
