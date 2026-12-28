"""Recount the recorded evidence, with no model calls or network access."""
from collections import Counter
from itertools import combinations, permutations, product
from math import comb
from pathlib import Path
import argparse
import csv
import json
import solve

SOURCE = "3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e"
BLOB = "1609701d2d73b0f785d28d247155886062d942f1"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def counts(data, omit=()):
    omitted = set(omit)
    table = data["tickets"]
    check(omitted.issubset(table), "unknown ticket")
    return [sum(row[i] == "1" for key, row in table.items() if key not in omitted)
            for i in range(len(data["systems"]))]


def validate(data):
    systems = data["systems"]
    n = len(systems)
    check(n >= 2 and data["tickets"], "incomplete table")
    check(len({r["name"] for r in systems}) == n, "duplicate system")
    for key, row in data["tickets"].items():
        check(key and len(row) == n and set(row) <= set("01"), "missing or non-binary data")
    if "bench" in data:
        check(data["sha"] == BLOB, "source mismatch")
        check(n == 11 and len(data["tickets"]) == {"Verified":500, "Multilingual":300}[data["bench"]],
              "unexpected population")
        totals = counts(data)
        for row, total in zip(systems, totals):
            check(abs(100 * total / len(data["tickets"]) - row["score"]) <= .0500001, "score mismatch")


def summarize(data, exclude=()):
    """Rows i, columns j count successes of i not matched by j."""
    n = len(data["systems"])
    omit = set(exclude)
    rows = [s for k, s in data["tickets"].items() if k not in omit]
    matrix = [[sum(s[i] == '1' and s[j] == '0' for s in rows) for j in range(n)] for i in range(n)]
    directions = [matrix[i][j] for i,j in permutations(range(n), 2)]
    return dict(size=len(rows), matrix=matrix, min_wins=min(directions),
                directions=sum(x>0 for x in directions), totals=counts(data,omit))


def minimum_pair_removals(data):
    """Fewest all-or-nothing omissions for a strict pairwise reversal. Other systems are ignored."""
    validate(data)
    z = summarize(data)
    names = [r["name"] for r in data["systems"]]
    for i,j in combinations(range(len(names)),2):
        a,b = (i,j) if z["totals"][i] >= z["totals"][j] else (j,i)
        gap = z["totals"][a] - z["totals"][b]
        yield dict(incumbent=names[a],challenger=names[b],lead=gap,
                   a_only=z["matrix"][a][b], b_only=z["matrix"][b][a],
                   removals=gap+1 if z["matrix"][b][a] else None)


def rotation(data):
    """A restricted three-way construction. The full-table ranking fixes the three systems."""
    validate(data)
    table = data["tickets"]
    totals = counts(data)
    order = sorted(range(len(totals)),key=lambda i:-totals[i])
    a,b,c = order[:3]
    top,next_score,third = [totals[i] for i in order[:3]]
    check(top > next_score == third > totals[order[3]], "requires an isolated tie for second")
    gap = top - next_score
    patterns = {k: "".join(s[j] for j in (a,b,c)) for k,s in table.items()}
    common = [k for k,x in patterns.items() if x == '100']
    # A compact demonstration with one omission per repository and the same pivot project.
    # The displayed project and five common omissions were deliberately chosen after inspection.
    pivot = 'matplotlib__matplotlib'
    base = sorted(min(t for t in common if solve.project(t)==repo) for repo in
                  ['astropy__astropy','psf__requests','pytest-dev__pytest',
                   'scikit-learn__scikit-learn','sympy__sympy'])
    check(len(set(base)) == gap, "unexpected initial gap")
    alternatives = []
    for target,pat in zip((a,b,c),('011','101','110')):
        omit = min(t for t,p in patterns.items() if p==pat and solve.project(t)==pivot)
        scores = counts(data, [*base,omit])
        check(scores.index(max(scores))==target and scores.count(max(scores))==1, "not unique")
        alternatives.append(dict(target=target,omit=omit,scores=scores))
    h = Counter(patterns.values())
    r = gap+1
    possible = [comb(h["100"]+h[p],r)-comb(h["100"],r) for p in ("101","110")]
    return dict(fixed=base, tie=counts(data,base), scenarios=alternatives,minimum=r,
                exactly_one_challenger=sum(possible),total_subsets=comb(len(table),r),
                by_challenger=possible,patterns=dict(h))


def panels(data):
    """Smallest shared pool allowing a different unique perfect winner for every system."""
    validate(data)
    n = len(data["systems"])
    table = data["tickets"]
    buckets = solve.partition(table)
    lower = next(m for m in range(1,n+1) if comb(m,m//2) >= n)
    by_size = {}
    for k in range(lower,n+1):
        nodes = [0]*(k+1)
        total = distinct = wide = 0
        ties = Counter()
        diverseties = Counter()
        selected = None
        for rows in solve.search(buckets,k,nodes):
            distinct += 1
            scores = [col.count('1') for col in zip(*rows)]
            equal = len(set(scores))==1
            for ids in product(*(buckets[x] for x in rows)):
                total += 1
                if equal:
                    ties[str(scores[0])] += 1
                if len(set(map(solve.project,ids)))!=k:
                    continue
                wide += 1
                if equal:
                    diverseties[str(scores[0])] += 1
                    # Prefer more kept tasks, then the lexicographically first set of IDs.
                    item = (-scores[0],sorted(ids))
                    if selected is None or item<selected:
                        selected = item
        by_size[str(k)] = dict(pattern_sets=distinct,subsets=total,wide=wide,
                               equal=dict(ties),wide_equal=dict(diverseties),nodes=sum(nodes))
        if total: break
    check(selected is not None, "no balanced diverse panel at the minimum")
    score = -selected[0]
    panel = selected[1]
    scenarios = []
    for i in range(n):
        kept = [t for t in panel if table[t][i]=='1']
        result = [sum(table[t][j]=='1' for t in kept) for j in range(n)]
        check(len(kept)==score and result[i]==score and result.count(score)==1, "invalid witness")
        scenarios.append(dict(kept=kept,scores=result))
    remaining = summarize(data,panel)
    projects = set(map(solve.project,panel))
    elsewhere = summarize(data,[t for t in table if solve.project(t) in projects])
    return dict(search=by_size, minimum=k,selected=panel,equal=score,scenarios=scenarios,
                remaining=dict(size=remaining['size'],directions=remaining['directions'],
                               min_wins=remaining['min_wins']),
                other_projects=dict(size=elsewhere['size'],directions=elsewhere['directions']))


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        rows = csv.reader(f)
        header = next(rows, [])
        check(len(header)>=3 and header[0]=="task" and all(header),"header must be task,A,B,...")
        data = {"systems":[{"name":n} for n in header[1:]],"tickets":{}}
        for row in rows:
            check(len(row)==len(header) and all(x in ('0','1') for x in row[1:]),"invalid row")
            check(row[0] not in data["tickets"], "duplicate task")
            data["tickets"][row[0]] = "".join(row[1:])
    validate(data)
    return data


def report():
    output = {}
    for name in ("Verified","Multilingual"):
        d = solve.load(name)
        output[name] = dict(full=summarize(d),panel=panels(d))
        if name=="Verified":
            output[name]["rotation"]=rotation(d)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv",type=Path,help="Your own binary matrix with header task,A,B,...")
    parser.add_argument("--json",action="store_true")
    args = parser.parse_args()
    if args.csv:
        print(json.dumps(list(minimum_pair_removals(read_csv(args.csv))),indent=2))
    else:
        out = report()
        if args.json:
            print(json.dumps(out,indent=2))
        else:
            for name,rows in out.items():
                p=rows['panel']
                print(name,'| minimum',p['minimum'],'| equal successes',p['equal'],'|',p['remaining'])
            print('Verified | three alternatives, first three counts:')
            for r in out['Verified']['rotation']['scenarios']:
                print(r['omit'],r['scores'][:3])
