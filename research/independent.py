"""Recount PLAN-10 and HAL from local data with the Python standard library.

Run python -B research/independent.py DIRECTORY from the repository root.
The directory holds six ProEval CSVs, item_level_results.csv.gz and
hal_response_matrix.csv. The other inputs are bundled with this checkout.
This second implementation is an internal check. It imports no audit engine.
"""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import io
from itertools import combinations, product
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
BLOCKS = (10, 5, 20)
PROEVAL = {
    "gsm8k": "81c95040812afa429807acab028ec2caee97eaa0162a135829b72b8d9d9d9736",
    "svamp": "64e38a7b1fd26033154a1aa0912c29cf37fcaa785f48f786e5c1653ee5f02908",
    "mmlu": "703892b33a80701f31ea87c7768f7c1de9d33f261089239234a8b9ac16596cb0",
    "strategyqa": "58d5c71732bded0a4b9ea43146e41f3408e29dc03af4245236ce52bf24975b32",
    "gqa": "89949cd9e6d12150f9d17cdbf3e9b9f8f1d3cb70712e84229248bc5883bd421c",
    "jigsaw": "450c45a78d38c4936a892f10dbb44d8ad3913d9745e49c9bffc6a81412dc5af8",
}
WB = "6035fb112bbb4fb48cd56d643898cac43c42c2d11bc6d2bb0e595d8d31ea2216"
HAL = "3878c719e2bf0364aadfa40c1ba94ec39284d82b97e1a345bf254f479899c185"


def source(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name} differs from the frozen source")
    if path.suffix == ".gz":
        raw = gzip.decompress(raw)
    return io.StringIO(raw.decode("utf-8"), newline="")


def proeval(folder, name):
    with source(folder / f"{name}_predictions.csv", PROEVAL[name]) as stream:
        reader = csv.reader(stream, strict=True)
        heads = next(reader)
        labels = [i for i, h in enumerate(heads) if h.startswith("label_")]
        models = [heads[i].removeprefix("label_") for i in labels]
        index = heads.index("index")
        rows = {}
        for fields in reader:
            row = int(fields[index])
            if row in rows or len(fields) != len(heads):
                raise ValueError(f"Invalid record in {name}")
            # Each label represents an error. Invert it before comparing runs.
            rows[row] = tuple({"0.0": 1, "1.0": 0}[fields[i]] for i in labels)
    return models, [rows[i] for i in range(len(rows))]


def swe(track):
    path = HERE.parent / "examples" / f"{track}.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        _, _, *models = next(reader)
        rows = {}
        for task, repo, *v in reader:
            if task in rows or repo != task.rsplit("-", 1)[0]:
                raise ValueError(f"Invalid task or repository on {track}")
            rows[task] = repo, tuple({"0": 0, "1": 1}[x] for x in v)
    return models, list(rows.values())


def mmlu_pro():
    data = json.loads((HERE / "domain_counts.json").read_bytes())
    models = list(data["source"]["counts"])
    total = Counter()
    for trial in map(str, range(10)):
        rows = []
        for domain, freqs in data["runs"][trial].items():
            patterns = product((0, 1), repeat=len(models))
            for pattern, n in zip(patterns, freqs, strict=True):
                if type(n) is not int or n < 0:
                    raise ValueError("Invalid MMLU-Pro frequency")
                rows.extend([(domain, pattern)] * n)
                total.update({m: x * n for m, x in zip(models, pattern)})
        yield "mmlu-pro-" + trial, models, rows
    if dict(total) != data["source"]["counts"]:
        raise ValueError("MMLU-Pro frequencies disagree with source totals")


def workbench(folder):
    obs = defaultdict(dict)
    meta = {}
    with source(folder / "item_level_results.csv.gz", WB) as stream:
        for d in csv.DictReader(stream, strict=True):
            if d["run_group"] != "revisited_2026":
                continue
            if d["tool_selection"] != "all" or d["ground_truth_version"] != "v2":
                raise ValueError("Unexpected WorkBench selection")
            t, g, m = d["task_id"], (d["domain"], d["base_template"]), d["model"]
            if meta.setdefault(t, g) != g or m in obs[t]:
                raise ValueError("Inconsistent WorkBench observation")
            obs[t][m] = {"True": 1, "False": 0}[d["correct"]]
    models = sorted({m for row in obs.values() for m in row})
    labels = {g: f"t{i:02}" for i, g in enumerate(sorted(set(meta.values())))}
    return models, [(labels[meta[t]], tuple(d[m] for m in models)) for t, d in obs.items()]


def agent_data(folder):
    # Compute each task union before rejecting any incomplete runs.
    by_suite = defaultdict(lambda: defaultdict(list))
    with source(folder / "hal_response_matrix.csv", HAL) as stream:
        reader = csv.reader(stream, strict=True)
        next(reader)
        for run, bench, task, agent, model, effort, score in reader:
            by_suite[bench][run].append((task, (agent, model, effort), score))
    for bench, runs in by_suite.items():
        tasks = sorted({t for records in runs.values() for t, _, _ in records})
        columns = []
        for run in sorted(runs):
            records = runs[run]
            if len({triple for _, triple, _ in records}) != 1:
                continue
            if sorted(t for t, _, _ in records) != tasks:
                continue
            if any(s not in ("0", "1") for _, _, s in records):
                continue
            columns.append([int(s) for _, _, s in sorted(records)])
        if len(columns) < 2:
            raise ValueError(f"Cannot reproduce {bench} with fewer than two complete runs")
        names = [f"r{i:03}" for i in range(len(columns))]
        yield bench, names, list(zip(*columns, strict=True)), len(runs) - len(columns)


def audit(models, rows):
    """Keep a set of passing task IDs per group and system."""
    if len(models) != len(set(models)) or len(models) < 2 or len(rows) < 3:
        raise ValueError("Need distinct systems and at least three tasks")
    sizes = Counter(g for g, _ in rows)
    groups = sorted(sizes)
    passed = {m: {g: set() for g in groups} for m in models}
    for i, (g, bits) in enumerate(rows):
        for m, bit in zip(models, bits, strict=True):
            if bit:
                passed[m][g].add(i)
    points = {m: sum(map(len, passed[m].values())) for m in models}
    rank = sorted(models, key=lambda m: (-points[m], m))
    order = sorted(groups, key=lambda g: (-sizes[g], g))
    cap = min(len(rows) - 1, len(groups))

    def packet_size(roster, budget, answers):
        names = sorted(roster)
        table = [{"name": g, "rows": sizes[g], "passes": [len(passed[m][g]) for m in names]}
                 for g in groups]
        packet = dict(systems=names, budget=budget, answers=answers, format="benchflip/1", groups=table)
        return len(json.dumps(packet, ensure_ascii=False, separators=(",", ":")).encode())

    def inspect(a, b):
        need = points[a] - points[b] + 1
        # A legal pair of deletions can reverse a one-point gap only if both
        # tasks were passed exclusively by the original leader in this pair.
        wins = {g: len(passed[a][g] - passed[b][g]) for g in groups}
        cross = sum(x * y for x, y in combinations(wins.values(), 2)) if need == 2 else 0
        flip = min(cap, sum(bool(x) for x in wins.values())) >= need

        # Reconstruct the minimum and maximum possible number of helpful
        # groups from margins alone. Then replay the proposed order of queries.
        lower = 0
        ask = []
        for g in order:
            u, v = len(passed[a][g]), len(passed[b][g])
            if u > v:
                lower += 1
            elif u and v < sizes[g]:
                ask.append(g)
        upper = lower + len(ask)
        evidence = []
        for g in ask:
            if not lower < need <= min(upper, cap):
                break
            answer = bool(wins[g])
            evidence.append(dict(group=g, rival=b, yes=answer))
            lower += answer
            upper -= not answer
        if (min(lower, cap) >= need) != flip or (min(upper, cap) >= need) != flip:
            raise ValueError(f"Counts disagree with the task sets for {a} and {b}")
        return dict(need=need, flip=flip, ungrouped=sum(wins.values()) >= need,
                    evidence=evidence, witnesses=cross)

    counts = Counter({k: 0 for k in ("ties", "eligible", "one", "unrestricted", "witnesses",
                                     "threshold_possible", "resolved_by_counts")})
    for mode in ("two", "threshold"):
        for key in ("open", "answers", "flips", "start_bytes", "end_bytes"):
            counts[f"{mode}_{key}"] = 0
    rivals = []
    for a, b in combinations(rank, 2):
        if points[a] == points[b]:
            counts["ties"] += 1
            continue
        p = inspect(a, b)
        if a == rank[0]:
            rivals.append(p)
        one = p["need"] == 2
        counts["eligible"] += 1
        counts["one"] += one
        counts["threshold_possible"] += p["need"] <= cap
        counts["resolved_by_counts"] += one and not p["evidence"]
        counts["unrestricted"] += one and p["ungrouped"]
        counts["witnesses"] += p["witnesses"]
        counts["two_flips"] += bool(p["witnesses"])
        counts["threshold_flips"] += p["flip"]
        for mode, budget in (("two", 2), ("threshold", min(len(rows) - 1, p["need"]))):
            answers = p["evidence"] if p["need"] <= budget else []
            counts[mode + "_open"] += bool(answers)
            counts[mode + "_answers"] += len(answers)
            counts[mode + "_start_bytes"] += packet_size([a, b], budget, [])
            counts[mode + "_end_bytes"] += packet_size([a, b], budget, answers)
    out = dict(n=len(rows), systems=len(models), groups=len(groups), **counts)
    gap = points[rank[0]] - points[rank[1]]
    if gap == 0:
        return dict(out, leader=None, status="tied")
    minimum = min((p["need"] for p in rivals if p["flip"]), default=None)
    cases = [p for p in rivals if p["need"] == 2]
    answers = []
    # A single rival known to win from counts settles the entire leaderboard.
    if not any(p["flip"] and not p["evidence"] for p in cases):
        for p in cases:
            answers.extend(p["evidence"])
            if p["flip"]:
                break
    top = dict(open=int(bool(answers)), flips=int(minimum == 2), answers=len(answers),
               start_bytes=packet_size(models, 2, []), end_bytes=packet_size(models, 2, answers))
    return dict(out, leader=rank[0], gap=gap, minimum=minimum, top_review=top,
                status="vulnerable" if minimum == 2 else "stable")


def blocks(name, models, grades):
    for modulus in BLOCKS:
        rows = [(str(i % modulus), vec) for i, vec in enumerate(grades)]
        yield f"{name}-{modulus}", audit(models, rows)


def check(path, observed):
    expected = json.loads(path.read_bytes())
    if expected.keys() != observed.keys():
        raise ValueError(f"{path.name} cohort mismatch: {sorted(expected.keys() ^ observed.keys())}")
    for key in observed:
        # Comparing serialized values also rejects bool substitutes for 0 and 1.
        if json.dumps(observed[key], sort_keys=True) != json.dumps(expected[key], sort_keys=True):
            raise ValueError(f"{path.name} mismatch for {key}: {observed[key]}")


def verify(folder):
    cohorts = {}
    for name in PROEVAL:
        cohorts.update(blocks(name, *proeval(folder, name)))
    for track in ("verified", "multilingual"):
        cohorts[track] = audit(*swe(track))
    cohorts["workbench"] = audit(*workbench(folder))
    for name, models, rows in mmlu_pro():
        cohorts[name] = audit(models, rows)
    check(HERE / "cohorts.json", cohorts)
    agents = {}
    for name, models, grades, excluded in agent_data(folder):
        for key, result in blocks(name, models, grades):
            agents[key] = dict(result, excluded=excluded)
    check(HERE / "agents.json", agents)
    print(f"Matched {len(cohorts)} cohort checks and {len(agents)} HAL checks.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    csv.field_size_limit(16 * 1024**2)
    verify(cli.parse_args().directory)
