"""Reproduce the independent non-code check on counts. No individual responses required."""
from pathlib import Path
from collections import defaultdict
import hashlib
import argparse
import json

from oneticket.joint import release, identify, observed
from oneticket.table import from_rows, require

ROOT = Path(__file__).resolve().parent
DATA = ROOT/"research"/"domain_counts.json"


def rebuild(folder, source):
    """Optional check from a byte-exact checkout of the referenced trial files."""
    grouped = defaultdict(list)
    for n,(name,sha) in enumerate(source["files"].items()):
        raw = (Path(folder)/name).read_bytes()
        require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==sha,
                "unexpected Git blob")
        require(len(raw.splitlines()) == 20000, "truncated file")
        for line in raw.splitlines():
            rec = json.loads(line)
            key = rec["k"],rec["domain"],rec["item_id"]
            require(not rec["is_missing"] and len(grouped[key])==n, "missing or duplicate trial")
            grouped[key].append(int(rec["is_correct"]))
    out = {}
    for (k,domain,_),row in grouped.items():
        require(len(row)==4, "missing outcome")
        counts = out.setdefault(str(k),{}).setdefault(domain,[0]*16)
        counts[int("".join(map(str,row)),2)] += 1
    return out


def run(data):
    output = []
    for k in range(10):
        # Generate anonymous row labels from frequency cells only.
        rows = []
        for domain, cells in data["runs"][str(k)].items():
            for pattern,count in enumerate(cells):
                for _ in range(count):
                    rows.append([str(len(rows)),domain,*f"{pattern:04b}"])
        require(len(rows)==2000, "incomplete table")
        t = from_rows(["task","group",*data["source"]["counts"]],rows)
        audit = identify(release(t))
        actual = observed(t)["constructions"]
        require(audit["minimum"] <= actual <= audit["maximum"], "unexpected count")
        output.append(dict(trial=k, compatible=audit["compatible_histograms"],
                           core_ceiling=audit["core_ceiling"], minimum=audit["minimum"],
                           observed=actual, maximum=audit["maximum"]))
    return output


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--upstream", type=Path)
    args = cli.parse_args()
    data = json.loads(DATA.read_bytes())
    if args.upstream:
        require(rebuild(args.upstream,data["source"])==data["runs"], "source mismatch")
    print(json.dumps(run(data),indent=2))
