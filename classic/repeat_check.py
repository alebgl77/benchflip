"""Independent secondary sensitivity check on four models. No SWE-bench tasks here."""
from itertools import combinations, product
from collections import Counter
from math import prod
from solve import load

def summary(items):
    counts=Counter()
    stable=Counter()
    for item,domain,initial,later in items:
        counts[initial,domain]+=1
        if later==''.join('5' if bit=='1' else '0' for bit in initial):
            stable[initial,domain]+=1
    patterns=sorted({p for p,d in counts})
    domains=sorted({d for p,d in counts})
    total=same=0
    # Four different response patterns are necessary: 3 binary coordinates
    # cannot encode 4 pairwise non-containing success sets (Sperner).
    for sigs in combinations(patterns,4):
        cols=list(zip(*sigs))
        if len(set(cols))!=4 or any(col.count('1')!=2 for col in cols):
            continue
        for groups in product(domains,repeat=4):
            if len(set(groups))!=4: continue
            keys=list(zip(sigs,groups))
            total+=prod(counts[key] for key in keys)
            same+=prod(stable[key] for key in keys)
    return {'eligible_items':len(items),'panels':total,'repeat_all_16_cells':same}

if __name__=='__main__':
    print(summary(load('repeats')['items']))
