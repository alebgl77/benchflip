"""Strict, exact, rectangular input. No imputation or alignment by row order."""
import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def decode(text):
    def parse_numeric(raw):
        number(raw)
        return Decimal(raw)
    return json.loads(text, object_pairs_hook=unique_object, parse_float=parse_numeric,
                      parse_constant=reject_constant)


def label(value):
    require(isinstance(value, str) and value == value.strip() and value.isprintable()
            and 0 < len(value) <= 512, f"invalid identifier {str(value)[:60]!r}")
    return value


def number(value):
    raw = str(value)
    require(len(raw) <= 90 and re.fullmatch(
        r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?", raw),
        f"invalid or missing score {raw[:60]!r}")
    parts = Decimal(raw).as_tuple()
    require(abs(parts.exponent) <= 60 and len(parts.digits) <= 60,
            "score outside the supported 60-digit precision or scale")
    return int("".join(map(str, parts.digits))) * (-1 if parts.sign else 1), parts.exponent


@dataclass(frozen=True)
class Table:
    names: tuple
    tasks: tuple
    groups: tuple
    columns: tuple
    scale: int
    digest: str
    has_group: bool = True

    @property
    def binary(self):
        return all(x in (0, self.scale) for col in self.columns for x in col)


def from_rows(header, rows, digest=""):
    header = [label(x) for x in header]
    require(len(set(header)) == len(header), "duplicate header")
    require("task" in header, "expected a task column")
    scores = [i for i, value in enumerate(header) if value not in ("task", "group")]
    require(len(scores) >= 2, "need at least two systems")
    task_i = header.index("task")
    group_i = header.index("group") if "group" in header else None
    tasks, groups, seen = [], [], set()
    columns = [[] for _ in scores]
    places = 0
    for idx, row in enumerate(rows, 1):
        require(len(row) == len(header), f"row {idx} has wrong width")
        task = label(row[task_i])
        require(task not in seen, f"duplicate task {task!r}")
        seen.add(task)
        tasks.append(task)
        groups.append(label(row[group_i]) if group_i is not None else "all")
        for col, i in zip(columns, scores):
            val, exp = number(row[i])
            places = max(places, -exp)
            col.append((val, exp))
    require(len(tasks) > 0, "no tasks")
    values = tuple(tuple(v * 10 ** (places + e) for v, e in col) for col in columns)
    return Table(tuple(header[i] for i in scores), tuple(tasks), tuple(groups), values,
                 10**places, digest, group_i is not None)


def read(path):
    source = Path(path)
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    data = raw.decode("utf-8-sig")
    ext = source.suffix.lower()
    if ext in (".csv", ".tsv"):
        reader = csv.reader(io.StringIO(data, newline=""), strict=True,
                            delimiter="," if ext == ".csv" else "\t")
        return from_rows(next(reader, []), reader, digest)
    require(ext in (".json", ".jsonl", ".ndjson"), "use CSV, TSV, JSON or JSONL")
    values = decode(data) if ext == ".json" else [decode(x) for x in data.splitlines()]
    require(isinstance(values, list) and values and isinstance(values[0], dict),
            "expected a nonempty array or stream of row objects")
    header = list(values[0])
    def aligned():
        for row in values:
            require(isinstance(row, dict) and row.keys() == values[0].keys(),
                    "inconsistent keys in JSON rows")
            yield [row[key] for key in header]
    return from_rows(header, aligned(), digest)
