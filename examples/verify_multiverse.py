"""Reconstruct the pinned raw CSV and count exact winner changes by exhaustive deletion."""
import csv
import hashlib
import itertools
from collections import Counter
from decimal import Decimal, localcontext
from pathlib import Path

DATA = Path(__file__).with_name("multiverse.csv")
BLOB = "87edfccf5821775561e7c1c6bdb99b285c5c9336"
FLAGGED = "BenzeneConcentration_disc_nmv"
PIVOT = "UIPRMD-SASLR-C"
PAIR = frozenset(("KERAAL-RTK", "UIPRMD-DS-C"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_data():
    with DATA.open(encoding="utf-8", newline="") as source:
        head, *rows = csv.reader(source)
    require(head[:2] == ["task", "group"], "unexpected header")
    models = head[2:]
    raw = ["Estimators:," + ",".join(models)]
    table = {}
    for task, group, *scores in rows:
        require(task not in table and len(scores) == 17, "invalid row")
        tag = {"eq": "equalized", "nmv": "imputed", "disc": "discretized"}
        require(group == tag.get(task.rsplit("_", 1)[-1], "other"), "group mismatch")
        raw.append(",".join([task] + scores))
        table[task] = tuple(map(Decimal, scores))
    payload = ("\n".join(raw) + "\n").encode()
    blob = b"blob " + str(len(payload)).encode() + b"\x00" + payload
    require(hashlib.sha1(blob).hexdigest() == BLOB, "different Git blob")
    return models, table


def recount(models, table):
    """Compute every surviving sum from scratch, independent of the audit engine."""
    n = len(table)
    extra = {"EthanolConcentration", "HandMovementDirection", "LowCost"}
    partners = {"AtrialFibrillation", "IRDS-SAL", "IRDS-SFR", "PEMS-SF"}
    if FLAGGED not in table:
        partners.update(extra)
    expected = {frozenset((PIVOT, x)): "MRHydra" for x in partners}
    expected[PAIR] = "RDST"
    observed = {}
    with localcontext() as context:
        context.prec = 40
        for size in range(3):
            results = Counter()
            for drop in itertools.combinations(table, size):
                kept = (row for t, row in table.items() if t not in drop)
                sums = [sum(col) for col in zip(*kept)]
                best = max(sums)
                require(sums.count(best) == 1, "unexpected tie")
                winner = models[sums.index(best)]
                results[winner] += 1
                if winner != "HC2":
                    observed[frozenset(drop)] = winner
            print(n, "datasets,", size, "omitted", dict(results))
    require(observed == expected, "unexpected winner changes")


if __name__ == "__main__":
    names, matrix = read_data()
    recount(names, matrix)
    recount(names, {k: v for k, v in matrix.items() if k != FLAGGED})
