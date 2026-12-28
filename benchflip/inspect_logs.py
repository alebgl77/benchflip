"""Offline reader for the binary accuracy subset of Inspect AI v2 logs.

Format and accuracy contract
https://inspect.aisi.org.uk/eval-logs.html
https://github.com/UKGovernmentBEIS/inspect_ai/blob/5795c46689666d72b9833e9e7142f8de56996947/src/inspect_ai/log/_recorders/eval.py
https://github.com/UKGovernmentBEIS/inspect_ai/blob/5795c46689666d72b9833e9e7142f8de56996947/src/inspect_ai/scorer/_metrics/accuracy.py

Only the selected scorer is audited. The caller must check the intended
roster independently, including any selection made with Inspect's --limit.
"""
import hashlib
import json
import zipfile
import zlib
from decimal import Decimal
from pathlib import Path

from .table import decode, label, require


_FILE_BYTES = 128 << 20
_MEMBER_BYTES = 32 << 20
_EXPANDED_BYTES = 512 << 20
_MAX_ENTRIES = 50_000


class InspectRun(dict[str, int]):
    """Keep row fingerprints for local matching without retaining prompts."""

    def __init__(self, spec):
        super().__init__()
        self.hashes: dict[str, str] = {}
        self.task = label(spec.get("task"))
        self.task_version = spec.get("task_version", 0)
        require(type(self.task_version) in (str, int), "invalid Inspect task version")


def _object(value):
    require(isinstance(value, dict), "expected an Inspect object")
    return value


def _array(value):
    require(isinstance(value, list), "expected an Inspect list")
    return value


def _parse(raw):
    try:
        return decode(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        raise ValueError("invalid or duplicate data in Inspect JSON") from None


def _identifier(value):
    require(type(value) in (str, int), "invalid Inspect ID")
    return label(str(value))


def _count(value, expected):
    require(type(value) is int and value == expected, "inconsistent Inspect sample count")


def _aggregate(header, scorer):
    results = _object(header.get("results"))
    count = results.get("total_samples")
    require(type(count) is int and count > 0, "missing Inspect sample count")
    _count(results.get("completed_samples"), count)
    for optional in (results.get("logged_samples"), header.get("total_samples")):
        if optional is not None:
            _count(optional, count)
    matches = [s for s in _array(results.get("scores")) if _object(s).get("scorer") == scorer]
    require(len(matches) == 1, "expected one aggregate for the selected Inspect scorer")
    summary = matches[0]
    require(summary.get("name") == scorer and summary.get("reducer") is None,
            "expected an unreduced scalar Inspect score")
    for key, expected in (("scored_samples", count), ("unscored_samples", 0)):
        if summary.get(key) is not None:
            _count(summary[key], expected)
    metric = _object(_object(summary.get("metrics")).get("accuracy"))
    require(metric.get("name") == "accuracy" and metric.get("group") is None
            and metric.get("params", {}) == {} and metric.get("options", {}) == {},
            "expected default Inspect accuracy")
    accuracy = metric.get("value")
    require(type(accuracy) in (int, Decimal) and 0 <= accuracy <= 1,
            "invalid Inspect accuracy")
    params = _object(summary.get("params", summary.get("options", {})))
    signature = json.dumps(params, sort_keys=True, default=float, allow_nan=False)
    return count, accuracy, hashlib.sha256(signature.encode()).hexdigest()


def _grade(sample, scorer):
    require(type(sample.get("epoch")) is int and sample["epoch"] == 1,
            "expected Inspect epoch one")
    require(sample.get("completed", True) is True and sample.get("error") is None
            and sample.get("invalidation") is None and sample.get("limit") is None,
            "incomplete or invalidated Inspect sample")
    score = _object(_object(sample.get("scores")).get(scorer))
    require(score.get("reason") is None, "abnormal Inspect score")
    value = score.get("value")
    if value in ("C", "I"):
        return int(value == "C")
    require(type(value) in (int, Decimal) and value in (0, 1),
            "expected Inspect C, I, 1 or 0")
    return int(value)


def _fingerprint(sample):
    prompt, choices, target = (sample.get(k) for k in ("input", "choices", "target"))
    def strings(values):
        return isinstance(values, list) and all(isinstance(x, str) for x in values)

    require(isinstance(prompt, str) and not prompt.startswith("attachment://")
            and (choices is None or strings(choices)) and (isinstance(target, str) or strings(target)),
            "expected text input, choices and target in Inspect sample")
    raw = json.dumps([prompt, choices, target], separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


def _read(header, samples, scorer):
    require(type(header.get("version")) is int and header["version"] == 2,
            "expected Inspect log version 2")
    require(header.get("status") == "success" and header.get("error") is None
            and header.get("invalidated", False) is False and not header.get("config_updates"),
            "expected a successful Inspect log with fixed settings")
    spec = _object(header.get("eval"))
    run = InspectRun(spec)
    config = _object(spec.get("config"))
    if config.get("epochs") is not None:
        _count(config["epochs"], 1)
    count, accuracy, run.scorer_hash = _aggregate(header, scorer)
    for filename, sample in samples:
        key = _identifier(_object(sample).get("id"))
        for field in ("run_id", "task_id", "eval_id"):
            require(field not in sample or sample[field] == spec.get(field), "mixed Inspect runs")
        require(filename is None or filename == f"samples/{key}_epoch_1.json",
                "Inspect sample name disagrees with ID or epoch")
        require(key not in run, "duplicate Inspect sample ID")
        run[key] = _grade(sample, scorer)
        run.hashes[key] = _fingerprint(sample)
    _count(len(run), count)
    dataset = _object(spec.get("dataset"))
    if dataset.get("sample_ids") is not None:
        ids = _array(dataset["sample_ids"])
        require(len(ids) == count and {_identifier(v) for v in ids} == run.keys(),
                "Inspect IDs disagree with the logged roster")
    selected, limit = config.get("sample_id"), config.get("limit")
    if selected is not None:
        selected = selected if isinstance(selected, list) else [selected]
        require(len(selected) == count and {_identifier(v) for v in selected} == run.keys(),
                "Inspect sample filter differs from logged IDs")
    if limit is not None:
        require(type(limit) is int and limit >= count and selected is None,
                "expected a single numeric Inspect limit or a sample filter")
    size = dataset.get("samples")
    if size is not None:
        require(type(size) is int and size >= count, "invalid Inspect dataset size")
        if selected is None:
            _count(size if limit is None else min(size, limit), count)
    require(abs(Decimal(sum(run.values())) / count - accuracy) <= Decimal("1e-12"),
            "Inspect accuracy does not match the sample scores")
    return run


def _archive(stream, scorer):
    with zipfile.ZipFile(stream) as archive:
        members = archive.infolist()
        names = {m.filename for m in members}
        require(len(members) <= _MAX_ENTRIES and len(names) == len(members)
                and "header.json" in names and "summaries.json" in names,
                "incomplete, duplicate or excessive Inspect archive entries")
        require(sum(m.file_size for m in members) <= _EXPANDED_BYTES,
                "Inspect archive exceeds expanded size limit")

        def read(name):
            entry = archive.getinfo(name)
            require(entry.file_size <= _MEMBER_BYTES and not entry.flag_bits & 1
                    and entry.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                    "unsupported or oversized Inspect archive member")
            return _parse(archive.read(entry))

        header = _object(read("header.json"))
        require(header.get("samples") is None, "ambiguous Inspect archive samples")
        samples = ((m.filename, read(m.filename)) for m in members
                   if m.filename.startswith("samples/") and not m.is_dir())
        run = _read(header, samples, scorer)
        summaries = _array(read("summaries.json"))
        _count(len(summaries), len(run))
        require({_identifier(_object(s).get("id")): _grade(s, scorer) for s in summaries} == run,
                "Inspect summaries disagree with samples")
        return run


def read_inspect(path: Path, scorer: str) -> InspectRun:
    """Read one finished v2 .json or .eval without extraction or remote access."""
    label(scorer)
    require(path.suffix in (".eval", ".json"), "expected an Inspect .eval or .json log")
    require(path.is_file() and path.stat().st_size <= _FILE_BYTES,
            "missing or oversized Inspect log")
    with path.open("rb") as stream:
        if path.suffix == ".json":
            header = _object(_parse(stream.read(_FILE_BYTES + 1)))
            return _read(header, ((None, s) for s in _array(header.get("samples"))), scorer)
        try:
            return _archive(stream, scorer)
        except (zipfile.BadZipFile, EOFError, zlib.error, NotImplementedError):
            raise ValueError("invalid Inspect archive") from None
