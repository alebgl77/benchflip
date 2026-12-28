"""Recompute the retrospective sensitivity analysis specified in research/scope.md."""
import csv
import json
from collections import Counter
from itertools import combinations
from pathlib import Path
from benchflip.joint import identify, release
from benchflip.table import read, require

ROOT = Path(__file__).resolve().parent


def calculate():
    rows = []
    summary = {}
    for suite in ("verified", "multilingual"):
        table = read(ROOT / "examples" / (suite+".csv"))
        for pooled in (False, True):
            grouping = "pooled" if pooled else "repository"
            counts = Counter(quartets=0, ambiguous_histograms=0, ambiguous_count=0,
                             ambiguous_existence=0, observed_positive=0)
            for ids in combinations(range(len(table.names)),4):
                obj = release(table,indices=ids,pooled=pooled)
                r = identify(obj)
                full = release(table,reveal=list(obj['groups']),indices=ids,pooled=pooled)
                revealed = identify(full)
                actual = revealed["minimum"]
                require(revealed["identified"] and r["minimum"] <= actual <= r["maximum"],
                        "inconsistent observed count")
                if r["possible_counts"] is not None:
                    require(actual in r["possible_counts"], "count missing from support")
                counts.update(quartets=1, ambiguous_histograms=int(r["compatible_histograms"]>1),
                              ambiguous_count=int(not r["identified"]),
                              ambiguous_existence=int(r["minimum"]==0<r["maximum"]),
                              observed_positive=int(actual>0))
                rows.append([suite,grouping,*ids,r["core_ceiling"],r["compatible_histograms"],
                             r["minimum"],actual,r["maximum"]])
            summary[suite+"_"+grouping] = dict(counts)
    return summary,rows


if __name__ == "__main__":
    summary, rows = calculate()
    dest = ROOT / "research"
    with (dest/"quartets.csv").open("w",encoding="utf8",newline="") as f:
        out = csv.writer(f,lineterminator="\n")
        out.writerow(["suite","grouping","col0","col1","col2","col3","ceiling",
                      "compatible_histograms","low","observed","high"])
        out.writerows(rows)
    text = json.dumps(summary, indent=2, sort_keys=True)
    (dest/"sweep.json").write_text(text+"\n",encoding="utf8")
    print(text)
