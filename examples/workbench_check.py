"""Recount two selected WorkBench Revisited comparisons. No network or model calls.

Download item_level_results.csv.gz from the pinned revision and run from the root:
python -B examples/workbench_check.py item_level_results.csv.gz [--node] [--all]
https://github.com/olly-styles/WorkBench/blob/49c7dfd00c03d384ec59ea57374f50b766aa5613/data/results/item_level_results.csv.gz

These pairwise examples were selected retrospectively. Only the binary
'correct' field is scored. See WORKBENCH.md for the sampling procedure.
"""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchflip.table import from_rows
from benchflip.verdict import answer, check_source, evaluate, publish

SHA256 = "6035fb112bbb4fb48cd56d643898cac43c42c2d11bc6d2bb0e595d8d31ea2216"
# Domain, leader, rival, (rows, leader passes, rival passes), (subsets, ties, overtakes).
CASES = (
    ("analytics", "kimi-k2.6", "gemini-3.1-pro", (120, 114, 113), (6721, 424, 5)),
    ("calendar", "gemini-3.1-pro", "claude-opus-4.8", (110, 108, 107), (5611, 101, 0)),
)


def load(path):
    with path.open("rb") as src:
        raw = src.read(1_405_328)  # one more byte than the pinned file
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Expected the pinned WorkBench item_level_results.csv.gz")
    roster, grades = {}, {}
    with gzip.open(io.BytesIO(raw), "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["run_group"] != "revisited_2026":
                continue
            if (row["tool_selection"], row["ground_truth_version"]) != ("all", "v2"):
                raise ValueError("Unexpected WorkBench cohort")
            task, model = row["task_id"], row["model"]
            meta = row["domain"], row["base_template"]
            if not all((task, model, *meta)) or roster.setdefault(task, meta) != meta:
                raise ValueError("Inconsistent task or template")
            if (task, model) in grades or row["correct"] not in ("True", "False"):
                raise ValueError("Duplicate or invalid grade")
            grades[task, model] = int(row["correct"] == "True")
    if (len(roster), len({m for _, m in grades}), len(grades)) != (690, 24, 16560):
        raise ValueError("Incomplete task roster")
    templates = Counter(g for _, g in roster.values())
    if len(templates) != 69 or set(templates.values()) != {10}:
        raise ValueError("Unexpected template sizes")
    return roster, grades


def recount(rows):
    """Recompute scores on retained rows for every admissible subset."""
    subsets = ties = overtakes = 0
    for k in range(3):
        for drop in combinations(range(len(rows)), k):
            if len({rows[i][1] for i in drop}) != k:
                continue
            gap = sum(a - b for i, (_, _, a, b) in enumerate(rows) if i not in drop)
            subsets += 1
            ties += gap == 0
            overtakes += gap < 0
    return subsets, ties, overtakes


def review(packet, node):
    result = evaluate(packet)
    if node:
        output = subprocess.check_output(
            ["node", str(ROOT / "review/check.cjs"), "-"], input=json.dumps(packet).encode("utf-8"))
        if json.loads(output) != result:
            raise ValueError("The JavaScript and Python reviewers disagree")
    return result


def check(roster, grades, node, domain, leader, rival, scores, expected):
    tasks = sorted(t for t, (d, _) in roster.items() if d == domain)
    groups = Counter(roster[t][1] for t in tasks)
    labels = {g: str(i) for i, g in enumerate(sorted(groups), 1)}
    rows = [(t, labels[roster[t][1]], grades[t, leader], grades[t, rival]) for t in tasks]
    observed = len(rows), sum(r[2] for r in rows), sum(r[3] for r in rows)
    if observed != scores or set(groups.values()) != {10}:
        raise ValueError(f"{domain}: unexpected scores or template sizes")
    counts = recount(rows)
    if counts != expected:
        raise ValueError(f"{domain}: expected {expected}, recounted {counts}")
    table = from_rows(["task", "group", leader, rival], rows)
    before = publish(table, 2)
    if review(before, node)["status"] != "undetermined":
        raise ValueError(f"{domain}: expected an open question")
    after = answer(table, before)
    verdict = review(after, node)["status"]
    truth = "vulnerable" if counts[2] else "stable"
    if verdict != truth or check_source(table, after)["status"] != truth:
        raise ValueError(f"{domain}: expected {truth}, got {verdict}")
    print(f"{domain}: {leader} {observed[1]} vs {rival} {observed[2]} | "
          f"{counts[0]} subsets, {counts[1]} ties, {counts[2]} strict overtakes | "
          f"undetermined -> {verdict} after one answer")


def sweep(roster, grades):
    """Test every unequal pair on the full cohort and separately in each domain."""
    models = sorted({m for _, m in grades})
    domains = sorted({domain for domain, _ in roster.values()})
    labels = {g: str(i) for i, g in enumerate(sorted({g for _, g in roster.values()}))}
    total = Counter()
    for domain in [None, *domains]:
        tasks = sorted(t for t, (d, _) in roster.items() if domain is None or d == domain)
        group = [labels[roster[t][1]] for t in tasks]
        scores = {m: [grades[t, m] for t in tasks] for m in models}
        totals = {m: sum(scores[m]) for m in models}
        if domain is None:
            top = sorted(totals.values(), reverse=True)[:2]
            if top != [674, 664]:
                raise ValueError("Unexpected overall leaders")
            print(f"Overall top two: {top[0]} vs {top[1]} on {len(tasks)} tasks")
        counts = Counter()
        for a, b in combinations(models, 2):
            if totals[a] == totals[b]:
                counts["tied"] += 1
                continue
            if totals[b] > totals[a]:
                a, b = b, a
            rows = list(zip(tasks, group, scores[a], scores[b]))
            table = from_rows(["task", "group", a, b], rows)
            packet = publish(table, 2)
            report = evaluate(packet)
            if report["status"] == "undetermined":
                counts["open"] += 1
            while report["status"] == "undetermined":
                packet = answer(table, packet)
                report = evaluate(packet)
            # A lead of two or more cannot be overturned by two binary removals.
            # For a one-point lead, try every legal pair until a strict win appears.
            gap = totals[a] - totals[b]
            delta = [x - y for x, y in zip(scores[a], scores[b])]
            lost = gap == 1 and any(
                group[i] != group[j] and gap - delta[i] - delta[j] < 0
                for i, j in combinations(range(len(tasks)), 2))
            truth = "vulnerable" if lost else "stable"
            if report["status"] != truth or check_source(table, packet)["status"] != truth:
                raise ValueError(f"{domain or 'full'}: disagreement for {a} and {b}")
            counts[truth] += 1
            if packet["answers"]:
                counts["open_to_" + truth] += 1
        print(f"{domain or 'full'}: {counts['tied']} initial ties, {counts['open']} open, "
              f"{counts['stable']} stable, {counts['vulnerable']} vulnerable after review")
        total.update(counts)
    if total != Counter(tied=48, open=8, stable=1829, vulnerable=55,
                        open_to_vulnerable=7, open_to_stable=1):
        raise ValueError(f"Unexpected pair totals: {total}")
    print("1,884 eligible pair comparisons. Eight needed answers, seven of them vulnerable.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--node", action="store_true", help="cross-check both examples in Node.js")
    parser.add_argument("--all", action="store_true", help="also audit all pairs in Python")
    args = parser.parse_args()
    try:
        roster, grades = load(args.archive)
        for case in CASES:
            check(roster, grades, args.node, *case)
        if args.all:
            sweep(roster, grades)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
