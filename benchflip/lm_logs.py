"""Read a saved lm-evaluation-harness task without loading a model or a task.

Upstream contracts for --log_samples, result fields and the ordered task digest:
https://github.com/EleutherAI/lm-evaluation-harness/blob/65a25f43a712bceced763bcb2a1e31e16936253f/docs/interface.md
https://github.com/EleutherAI/lm-evaluation-harness/blob/65a25f43a712bceced763bcb2a1e31e16936253f/lm_eval/result_schema.py
https://github.com/EleutherAI/lm-evaluation-harness/blob/65a25f43a712bceced763bcb2a1e31e16936253f/lm_eval/loggers/evaluation_tracker.py#L249-L260

The upstream digest covers logged input hashes. It cannot authenticate grades,
model identity or provenance. Use trusted paired exports and a separate roster.
"""
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

from .table import decode, require


class LMGrades(dict[str, int]):
    """Compare all three attributes before combining two systems by ID."""

    def __init__(self, metadata: str):
        super().__init__()
        self.metadata = metadata
        self.hashes: dict[str, str] = {}
        self.targets: dict[str, str] = {}


def _object(text, location):
    try:
        value = decode(text)
    except (ValueError, RecursionError):
        raise ValueError(f"{location}: invalid JSON or duplicate field") from None
    require(isinstance(value, dict), f"{location}: expected a JSON object")
    return value


def _entry(summary, section, task, expected=dict):
    section_data = summary.get(section)
    require(isinstance(section_data, dict) and isinstance(section_data.get(task), expected),
            f"missing or invalid {section} entry for the requested task")
    return section_data[task]


def _validate_config(config, task, metric):
    require(config.get("task") == task, "task configuration mismatch")
    metrics = config.get("metric_list")
    default_means = {"acc", "acc_norm", "acc_bytes", "acc_mutual_info", "exact_match"}
    aggregation = None
    if metrics is not None:
        require(isinstance(metrics, list) and all(isinstance(m, dict) for m in metrics),
                "invalid metric_list")
        selected = [m for m in metrics if m.get("metric") == metric]
        require(len(selected) == 1, "metric missing or ambiguous in configuration")
        require(selected[0].get("higher_is_better", True) is True, "metric direction mismatch")
        aggregation = selected[0].get("aggregation")
    require(aggregation == "mean" or (aggregation is None and metric in default_means),
            "expected a mean aggregation")


def read_lm(path: Path, summary: Path, task: str, metric: str, filter_name: str) -> LMGrades:
    """Recount one binary mean on the effective roster, including limited runs."""
    for name in (task, metric, filter_name):
        require(isinstance(name, str) and name and name == name.strip() and "," not in name,
                "expected a task, metric and filter without commas")
    # Native exports share a timestamp. Also support archived, renamed pairs.
    stamp = r"\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}(?:\.\d+)?"
    native = re.fullmatch(rf"samples_(.+)_({stamp})", path.stem)
    if native:
        require(native[1] == task, "samples file belongs to a different task")
        dated = re.search(rf"_({stamp})$", summary.stem)
        require(not dated or dated[1] == native[2], "different export timestamps")
    report = _object(summary.read_text(encoding="utf-8"), "summary")
    config = _entry(report, "configs", task)
    _validate_config(config, task, metric)
    require(_entry(report, "higher_is_better", task).get(metric) is True,
            "expected a higher-is-better metric")
    counts = _entry(report, "n-samples", task)
    original, effective = counts.get("original"), counts.get("effective")
    require(type(original) is int and type(effective) is int and 0 < effective <= original,
            "invalid original or effective sample count")
    result = _entry(report, "results", task)
    n = result.get("sample_len", effective)
    require(type(n) is int and n == effective, "sample_len differs from effective count")
    require(result.get("name", task) == task, "result task mismatch")
    expected_hash = _entry(report, "task_hashes", task, str)
    versions, shots = report.get("versions"), report.get("n-shot")
    require(isinstance(versions, dict) and task in versions and isinstance(shots, dict)
            and type(shots.get(task)) is int and shots[task] >= 0, "missing task version or n-shot")
    require(config.get("num_fewshot", shots[task]) == shots[task], "n-shot mismatch")
    metadata = [task, metric, filter_name, config, versions[task], shots[task], original, effective,
                report.get("lm_eval_version")]
    grades = LMGrades(hashlib.sha256(json.dumps(
        metadata, sort_keys=True, default=float, allow_nan=False).encode()).hexdigest())
    filters = {k.partition(",")[2] for k in result if k.startswith(metric + ",")}
    require(filter_name in filters, "requested metric and filter missing in results")
    require(all(name and name.strip() == name and "," not in name for name in filters),
            "invalid filter in results")
    observed = {name: set() for name in filters}
    totals = dict.fromkeys(filters, 0)
    digest = hashlib.sha256()
    with path.open(encoding="utf-8") as samples:
        for line_num, line in enumerate(samples, 1):
            here = f"sample line {line_num}"
            row = _object(line, here)
            require(row.get("task", task) == row.get("task_name", task) == task,
                    f"{here}: mixed tasks")
            for field in ("run_id", "model_name"):
                require(field not in row or row[field] == report.get(field),
                        f"{here}: mixed runs")
            idx, name = row.get("doc_id"), row.get("filter")
            require(type(idx) is int and 0 <= idx < original, f"{here}: invalid doc_id")
            require(isinstance(name, str) and name in filters, f"{here}: unexpected filter")
            key = str(idx)
            require(key not in observed[name], f"{here}: duplicate doc_id for filter")
            observed[name].add(key)
            metrics = row.get("metrics")
            require(isinstance(metrics, list) and metrics.count(metric) == 1,
                    f"{here}: missing or duplicate metric")
            score = row.get(metric)
            require(type(score) in (int, Decimal) and score in (0, 1),
                    f"{here}: expected a binary grade")
            hashes = [row.get(k) for k in ("doc_hash", "prompt_hash", "target_hash")]
            require(all(isinstance(h, str) and re.fullmatch("[0-9a-f]{64}", h) for h in hashes),
                    f"{here}: invalid input hash")
            digest.update("".join(hashes).encode("ascii"))
            require(grades.hashes.setdefault(key, hashes[0]) == hashes[0]
                    and grades.targets.setdefault(key, hashes[2]) == hashes[2],
                    f"{here}: inconsistent document or target across filters")
            totals[name] += int(score)
            if name == filter_name:
                grades[key] = int(score)
    require(len(grades) == effective and all(ids == grades.keys() for ids in observed.values()),
            "incomplete sample roster or inconsistent filters")
    require(digest.hexdigest() == expected_hash, "samples do not match summary task hash")
    for name, total in totals.items():
        value = result[metric + "," + name]
        require(type(value) in (int, Decimal) and 0 <= value <= 1
                and abs(Decimal(total) / effective - value) <= Decimal("1e-12"),
                "recount differs from reported mean")
    return grades
