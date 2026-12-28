"""Compare the release's binary review modes with exhaustive common deletions."""
from itertools import combinations
from pathlib import Path
from random import Random
import sys

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parents[1]
if not (SOURCE / "oneticket" / "verdict.py").is_file():
    raise SystemExit(f"Release sources missing in {SOURCE}")
sys.path.insert(0, str(SOURCE))

from oneticket.table import from_rows
from oneticket.verdict import answer, check_source, complete, evaluate, publish


def brute_force(scores, groups, budget, leader):
    """Recount the remaining scores after every legal deletion until a strict loss."""
    rows = range(len(scores))
    for k in range(1, budget + 1):
        for subset in combinations(rows, k):
            if len({groups[i] for i in subset}) != k:
                continue
            kept = (scores[i] for i in rows if i not in subset)
            remaining = [sum(column) for column in zip(*kept)]
            if remaining[leader] < max(remaining):
                return "vulnerable"
    return "stable"


def main():
    rng = Random(173)
    checked = 0
    for trial in range(3100):
        m = rng.randint(2, 6)
        n = rng.randint(3, 10)
        scores = [[rng.randrange(2) for _ in range(m)] for _ in range(n)]
        groups = ["g" + str(rng.randrange(6)) for _ in range(n)]
        totals = [sum(column) for column in zip(*scores)]
        if totals.count(max(totals)) > 1:
            continue
        leader = totals.index(max(totals))
        budget = rng.randrange(n)
        table = from_rows(
            ["task", "group", *"ABCDEF"[:m]],
            [[str(i), groups[i], *row] for i, row in enumerate(scores)],
        )
        truth = brute_force(scores, groups, budget, leader)
        packet = publish(table, budget)
        while evaluate(packet)["status"] == "undetermined":
            if len(packet["answers"]) >= (m - 1) * len(set(groups)):
                raise AssertionError(f"Trial {trial}: question sequence did not terminate")
            packet = answer(table, packet)
        ordered = complete(table, budget)
        minimum = complete(table, budget, hindsight=True)
        observed = [check_source(table, p)["status"] for p in (packet, ordered, minimum)]
        if (packet != ordered or len(minimum["answers"]) > len(packet["answers"])
                or observed != [truth] * 3):
            raise AssertionError(
                f"Trial {trial}: {budget=}, {groups=}, {scores=}, {truth=}, "
                f"{observed=}, {packet=}, {ordered=}, {minimum=}"
            )
        checked += 1
    if checked != 2028:
        raise AssertionError(f"Unexpected test population: {checked} unique leaders")
    print(f"PASS: {checked} matrices with a unique leader, 3100 draws, seed 173")


if __name__ == "__main__":
    main()
