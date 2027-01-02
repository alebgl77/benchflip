"""Recount pinned public results. No model calls. See README.md for scope."""
import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import combinations
import json
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
WRITES = {
    "book_reservation", "cancel_reservation", "send_certificate",
    "update_reservation_baggages", "update_reservation_flights",
    "update_reservation_passengers",
}
# SWE-bench/SWE-bench#669. Every system loses exactly the same tasks.
FLAGGED = ["scikit-learn__scikit-learn-14710"] + [
    f"django__django-{n}" for n in (7530, 10097, 13023, 14122, 14315, 14404, 15569, 15863)
]
DURATIONS = {"9a707b81", "gpt4_7bc6cf22"}
DISPUTES = {"a2f3aa27", "gpt4_2f8be40d", "0a995998"}  # LongMemEval #66, #67, #70


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_source(entry, directory):
    name = Path(entry["path"]).name
    if directory is None:
        url = "https://raw.githubusercontent.com/{repo}/{ref}/{path}".format(**entry)
        with urlopen(url, timeout=90) as response:
            data = response.read()
    else:
        data = (directory / name).read_bytes()
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    require(blob == entry["sha"], f"Git blob mismatch for {name}")
    return data


def calls(messages):
    """Preserve request order even if replies arrive in another order."""
    requests, replies = {}, {}
    for msg in messages:
        if msg["role"] == "tool":
            key = msg["id"]
            require(key not in replies, "duplicate reply")
            error = msg["error"]
            require(error is msg["content"].startswith("Error:"), "ambiguous reply")
            replies[key] = error
        for call in msg.get("tool_calls") or []:
            key = call["id"]
            require(key not in requests, "duplicate request")
            require(msg["role"] == call["requestor"] == "assistant", "unexpected caller")
            requests[key] = (call["name"], json.dumps(call["arguments"], sort_keys=True))
    require(requests.keys() == replies.keys(), "unmatched call or reply")
    writes = {key: v for key, v in requests.items() if v[0] in WRITES}
    ok = tuple(v for key, v in writes.items() if not replies[key])
    return {
        "all": tuple(requests.values()), "writes": tuple(writes.values()),
        "non_error": ok, "unordered": tuple(sorted(ok)),
    }


def airline(files):
    """Compare trials only within one task and one archived configuration."""
    counts = {k: Counter() for k in ("pass", "fail", "mixed")}
    totals = Counter()
    changed = {}
    task_ids = {str(i) for i in range(50)}
    for data in files:
        doc = json.loads(data)
        model = doc["info"]["agent_info"]["llm"]
        require(model not in changed, "duplicate configuration")
        groups = defaultdict(dict)
        for sim in doc["simulations"]:
            trials = groups[sim["task_id"]]
            trial = sim["trial"]
            reward = sim["reward_info"]["reward"]
            require(trial not in trials and reward in (0, 1), "invalid trial or reward")
            view = calls(sim["messages"])
            trials[trial] = reward, view
            totals.update(trials=1, calls=len(view["all"]), attempts=len(view["writes"]),
                          errors=len(view["writes"]) - len(view["non_error"]))
        require(groups.keys() == task_ids, "Airline task mismatch")
        changed[model] = {}
        for task, trials in groups.items():
            require(trials.keys() == {0, 1, 2, 3}, "expected four trials")
            rewards, views = zip(*(trials[i] for i in range(4)))
            label = "mixed" if len(set(rewards)) > 1 else "pass" if rewards[0] else "fail"
            row = counts[label]
            row["groups"] += 1
            for key in views[0]:
                row[key] += int(len({v[key] for v in views}) > 1)
            if all(v["non_error"] for v in views):
                row["nonempty"] += 1
                row["nonempty_changed"] += int(len({v["unordered"] for v in views}) > 1)
            if label == "pass" and len({v["writes"] for v in views}) > 1:
                changed[model][task] = [[len(v["writes"]), len(v["non_error"])] for v in views]
    require(len(changed) == 4, "expected four configurations")
    return {"totals": totals, "groups": counts, "all_pass_write_changes": changed}


def exclusions(solved, flagged):
    """Count pair changes over the full power set, including no removals."""
    require(len(set(flagged)) == len(flagged), "duplicate task")
    base = {name: len(ids) for name, ids in solved.items()}
    first = max(base, key=base.get)
    pairs = list(combinations(sorted(base, key=base.get, reverse=True), 2))
    strict = [(a, b) for a, b in pairs if base[a] > base[b]]
    ties = [(a, b) for a, b in pairs if base[a] == base[b]]
    leads, broken = Counter(), Counter()
    reversals = new_ties = 0
    for size in range(len(flagged) + 1):
        for subset in combinations(flagged, size):
            scores = {name: len(ids.difference(subset)) for name, ids in solved.items()}
            leads[scores[first] - max(v for k, v in scores.items() if k != first)] += 1
            for a, b in strict:
                reversals += scores[a] < scores[b]
                new_ties += scores[a] == scores[b]
            for a, b in ties:
                if scores[a] != scores[b]:
                    broken[" > ".join(sorted((a, b), key=scores.get, reverse=True))] += 1
    return {
        "baseline": base,
        "excluding_all": {k: len(v.difference(flagged)) for k, v in solved.items()},
        "subsets_by_lead": {str(k): v for k, v in leads.items()},
        "strict_pairs": len(strict), "reversals": reversals, "new_ties": new_ties,
        "ties_broken": broken,
        "different_on": {f"{a} / {b}": sorted((solved[a] ^ solved[b]).intersection(flagged))
                         for a, b in ties},
    }


def verified(files):
    data, = files
    runs = next(r["results"] for r in json.loads(data)["leaderboards"] if r["name"] == "Verified")
    results = {}
    for day, version, n in (("2026-02-17", "2.0.0", 11), ("2025-08-07", "1.7.0", 5)):
        cohort = [r for r in runs if r["date"] == day and r["agent"] == "mini-SWE-agent"
                  and r.get("mini-swe-agent_version") == version and r.get("per_instance_details")]
        require(len(cohort) == n, "cohort size mismatch")
        ids = set(cohort[0]["per_instance_details"])
        require(len(ids) == 500 and ids.issuperset(FLAGGED), "missing Verified task")
        solved = {}
        for run in cohort:
            details = run["per_instance_details"]
            require(run["name"] not in solved and details.keys() == ids, "unaligned systems")
            require("System: Attempts - 1" in run["tags"], "expected one attempt")
            require(all(type(r["resolved"]) is bool for r in details.values()), "invalid label")
            solved[run["name"]] = {i for i in ids if details[i]["resolved"]}
        results[day] = exclusions(solved, FLAGGED)
    return results


def judgments(data):
    rows = {}
    for line in data.splitlines():
        r = json.loads(line)
        q = r["question_id"]
        label = r["autoeval_label"]["label"]
        require(isinstance(q, str) and q and q not in rows, "missing or duplicate ID")
        require(type(label) is bool and isinstance(r["hypothesis"], str), "bad judgment")
        rows[q] = (r["hypothesis"], label)
    return rows


def compare_caps(large, small):
    require(large.keys() == small.keys(), "different question sets")
    high = {q for q in large if large[q][1]}
    low = {q for q in small if small[q][1]}
    require(len(high) > len(low), "expected a strict lead at 320")
    reversed_pairs = []
    ties = pairs = 0
    for a, b in combinations(sorted(large), 2):
        gap = len(high) - len(low) - (a in high) - (b in high) + (a in low) + (b in low)
        pairs += 1
        ties += gap == 0
        if gap < 0:
            reversed_pairs.append([a, b])
    return {"scores": [len(high), len(low)], "gains": sorted(high - low),
            "losses": sorted(low - high), "pairs": pairs, "ties": ties,
            "reversals": reversed_pairs,
            "without_duration_pair": [len(s - DURATIONS) for s in (high, low)],
            "without_three_disputes": [len(s - DISPUTES) for s in (high, low)]}


def memory(files):
    small1, small2, large1, large2 = map(judgments, files)
    ids = set(small1)
    require(len(ids) == 500 and ids.issuperset(DURATIONS | DISPUTES), "question ID mismatch")
    for one, two in ((small1, small2), (large1, large2)):
        require(one.keys() == two.keys() == ids, "unaligned judgments")
        require(all(one[q][0] == two[q][0] for q in ids), "answer changed between passes")
    return [compare_caps(large1, small1), compare_caps(large2, small2)]


STUDIES = {"airline": airline, "verified": verified, "memory": memory}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=[*STUDIES, "all"])
    parser.add_argument("--data", type=Path, help="read unmodified files from this directory offline")
    args = parser.parse_args()
    sources = json.loads((HERE / "sources.json").read_bytes())
    expected = json.loads((HERE / "results.json").read_bytes())
    for name, study in STUDIES.items():
        if args.study in (name, "all"):
            result = study(read_source(item, args.data) for item in sources[name])
            print(name, json.dumps(result, indent=2))
            require(result == expected[name], f"{name} does not match results.json")


if __name__ == "__main__":
    main()
