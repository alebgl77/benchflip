"""Join verified, local scorer outputs to an independently prepared task manifest."""
import csv
from pathlib import Path

from .table import from_rows, label, require


def read_roster(path):
    groups = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        require(next(rows, None) == ["task", "group"], "expected task,group header")
        for row in rows:
            require(len(row) == 2, "expected exactly two roster columns")
            task, group = map(label, row)
            require(task not in groups, "duplicate task in roster")
            groups[task] = group
    require(groups, "empty roster")
    return groups


def from_logs(args):
    groups = read_roster(args.roster)
    names = [label(row[0]) for row in args.run]
    require(2 <= len(names) <= 256, "provide 2 to 256 named runs")
    require(len(set(names + ["task", "group"])) == len(names) + 2,
            "duplicate or reserved run name")
    require(0 <= args.budget < len(groups), "budget must be below the roster size")
    values, first = [], None
    for name, *paths in args.run:
        if args.op == "ingest-lm":
            from .lm_logs import read_lm
            run = read_lm(Path(paths[0]), Path(paths[1]), args.task, args.metric, args.filter)
            identity = (run.hashes, run.targets, run.metadata)
        else:
            from .inspect_logs import read_inspect
            run = read_inspect(Path(paths[0]), args.scorer)
            identity = (run.hashes, run.task, run.task_version, run.scorer_hash)
        require(run.keys() == groups.keys(), f"run {name} differs from the roster")
        require(first is None or first == identity, f"incompatible samples or task settings in {name}")
        if first is None:
            first = identity
        values.append(run)
    return from_rows(["task", "group", *names],
                     ([t, g, *(v[t] for v in values)] for t, g in groups.items()))
