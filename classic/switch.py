"""Construct and verify one-slot reversals among four systems in SWE-bench Verified."""
from itertools import combinations, product
from collections import Counter
import json
from solve import load, project
from audit import counts, validate, check

# A display choice among the valid six-project exclusions. None of these is a pivot.
FIXED = sorted(["astropy__astropy-13033","psf__requests-6028","pytest-dev__pytest-7490",
                "scikit-learn__scikit-learn-26194","sympy__sympy-22456","matplotlib__matplotlib-20826"])

def find(data):
    validate(data)
    table = data["tickets"]
    totals = counts(data)
    top = sorted(range(len(totals)),key=lambda i:-totals[i])[:4]
    # At the tight bound, the lowest contender has lost exactly its pivot success.
    tie = totals[top[-1]]-1
    deficit = [totals[i]-tie-1 for i in top]
    check(deficit == [6,1,1,0],"this generator is for the recorded top-four score gaps")
    rows = {t:''.join(bits[i] for i in top) for t,bits in table.items()}
    for repo in sorted(set(map(project,table))):
        options = [[t for t,s in rows.items() if project(t)==repo and s==m]
                   for m in ('1000','0100','0010','0001')]
        if not all(options):
            continue
        pivots = [min(group) for group in options]
        # All six fixed omissions must be successes for the leader. Use a different
        # non-pivot project for each and let systems 2 and 3 lose one separate case.
        allowed = lambda m: sorted(t for t,s in rows.items() if project(t)!=repo and s==m)
        for u,v in product(allowed('1100'),allowed('1010')):
            for base in combinations(allowed('1000'),4):
                fixed=sorted([*base,u,v])
                if len(set(map(project,fixed)))==6:
                    yield fixed,pivots

def certificate(data):
    examples=list(find(data))
    fixed,variants=next(pair for pair in examples if pair[0]==FIXED)
    removed=set(fixed+variants)
    table=data['tickets']
    totals=counts(data)
    core=counts(data,removed)
    rows=[]
    quotas=[]
    for i,pivot in enumerate(variants):
        missing=removed-{pivot}
        scores=counts(data,missing)
        check(scores.count(max(scores))==1 and scores.index(max(scores))==i,"winner")
        rows.append(dict(ticket=pivot,scores=scores,winner=i))
        quotas.append(Counter(project(t) for t in table if t not in missing))
    check(all(q==quotas[0] for q in quotas),"mismatched project weights")
    check(core[:4]==[377]*4 and len(table)-len(removed)==490,"core")
    check(totals==sorted(totals,reverse=True),"unanticipated ranking")
    # If fewer than 10 cases were outside the core, system 5 could not tie for first.
    check(totals[0]-9>totals[4],"fifth contender cannot be ruled out")
    # In any larger core the top four must tie at T <= 378 - 1.
    # The 3 distinct pivots for runners-up are all misses for the leader.
    minimum_outside=totals[0]-(totals[3]-1)+3
    check(len(removed)==minimum_outside,"lower bound not met")
    return dict(fixed=fixed,variants=rows,full=totals,core=core,maximum_core=len(table)-minimum_outside,
                panel_size=sum(quotas[0].values()),quotas=dict(quotas[0]),display_candidates=len(examples))

if __name__=='__main__':
    print(json.dumps(certificate(load('Verified')),indent=2))
