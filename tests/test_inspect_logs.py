"""Synthetic v2 records based on Inspect's tests/log/test_eval_log/log_formats.eval.

Upstream fixtures are intentionally excluded. The format is pinned in inspect_logs.
"""
import json
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch

from benchflip import inspect_logs
from benchflip.inspect_logs import read_inspect


def fixture():
    return {
        "version": 2, "status": "success",
        "eval": {"task": "quiz", "task_version": 4,
                 "dataset": {"samples": 2, "sample_ids": [1, "b"]},
                 "config": {"epochs": 1}},
        "results": {"total_samples": 2, "completed_samples": 2, "scores": [{
            "name": "match", "scorer": "match", "scored_samples": 2,
            "metrics": {"accuracy": {"name": "accuracy", "value": 0.5}}}]},
        "samples": [
            {"id": "b", "epoch": 1, "input": "second", "target": "B",
             "scores": {"match": {"value": "I"}}},
            {"id": 1, "epoch": 1, "input": "first", "choices": ["yes", "no"],
             "target": ["A"], "scores": {"match": {"value": "C"}}},
        ],
    }


class InspectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.plain = Path(tmp.name) / "scores.json"
        self.archive = Path(tmp.name) / "scores.eval"

    def read(self, record, scorer="match"):
        self.plain.write_text(json.dumps(record), encoding="utf-8")
        return read_inspect(self.plain, scorer)

    def pack(self, record, *, member_id="b", summaries=None):
        header = record.copy()
        rows = header.pop("samples")
        with zipfile.ZipFile(self.archive, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("header.json", json.dumps(header))
            z.writestr("summaries.json", json.dumps(rows if summaries is None else summaries))
            for name, row in zip((member_id, "1"), rows):
                z.writestr(f"samples/{name}_epoch_1.json", json.dumps(row))
            z.writestr("_journal/start.json", "{}")

    def test_native_zip_matches_json_by_id(self):
        record = fixture()
        self.pack(record)
        archive = read_inspect(self.archive, "match")
        record["samples"].reverse()
        plain = self.read(record)
        self.assertEqual(archive, {"1": 1, "b": 0})
        self.assertEqual(plain, archive)
        self.assertEqual(plain.hashes, archive.hashes)
        self.assertEqual((archive.task, archive.task_version), ("quiz", 4))
        self.assertEqual(sorted(self.archive.parent.iterdir()), [self.archive, self.plain])

    def test_older_v2_uses_dataset_size_before_limit(self):
        record = fixture()
        record["eval"]["dataset"]["samples"] = 100
        record["eval"]["config"] = {"limit": 2, "epochs": None}
        record["samples"][0]["scores"]["match"]["value"] = 0.0
        record["samples"][1]["scores"]["match"]["value"] = 1
        self.assertEqual(self.read(record), {"1": 1, "b": 0})

    def test_fingerprints_track_input_choices_target_but_ignore_output(self):
        original = self.read(fixture())
        for field in ("input", "choices", "target", "output"):
            record = fixture()
            record["samples"][1][field] = ["other"] if field == "choices" else "other"
            changed = self.read(record)
            self.assertEqual(original.hashes == changed.hashes, field == "output")
        record = fixture()
        record["results"]["scores"][0]["params"] = {"ignore_case": True}
        self.assertNotEqual(original.scorer_hash, self.read(record).scorer_hash)

    def test_reject_incomplete_or_unusable_runs(self):
        for path, invalid in [
            ("status", "cancelled"), ("version", 3), ("invalidated", True),
            ("eval.config.epochs", 2), ("eval.dataset.samples", 4),
            ("eval.config.limit", 1), ("eval.config.sample_id", [1, "z"]),
            ("eval.dataset.sample_ids", [1, "x"]), ("total_samples", 3),
            ("results.completed_samples", 1), ("results.logged_samples", 1),
            ("results.scores.0.scored_samples", True), ("results.scores.0.unscored_samples", 1),
            ("results.scores.0.reducer", "max"), ("results.scores.0.metrics", {}),
            ("results.scores.0.metrics.accuracy.name", "mean"),
            ("results.scores.0.metrics.accuracy.params", {"to_float": "custom"}),
            ("results.scores.0.metrics.accuracy.value", 0.501),
            ("results.scores.0.metrics.accuracy.value", True),
            ("samples.0.epoch", 2), ("samples.0.epoch", True), ("samples.0.id", "1"),
            ("samples.0.run_id", "different"),
            ("samples.0.error", {}), ("samples.0.invalidation", {}), ("samples.0.limit", {}),
            ("samples.0.completed", False), ("samples.0.input", "attachment://123"),
            ("samples.0.scores", {}), ("samples.0.scores.match.reason", "error"),
        ]:
            with self.subTest(path=path, invalid=invalid):
                record = fixture()
                part = record
                *prefix, last = path.split(".")
                for key in prefix:
                    part = part[int(key) if key.isdigit() else key]
                part[last] = invalid
                with self.assertRaises(ValueError):
                    self.read(record)

    def test_reject_ambiguous_scorer_or_missing_samples(self):
        with self.assertRaises(ValueError):
            self.read(fixture(), "another")
        record = fixture()
        record["results"]["scores"] *= 2
        with self.assertRaises(ValueError):
            self.read(record)
        record = fixture()
        record["samples"].pop()
        with self.assertRaises(ValueError):
            self.read(record)

    def test_reject_non_binary_and_duplicate_json(self):
        for value in ("P", "N", False, -1, 0.5, 2, "0", None, {}, [], float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                record = fixture()
                record["samples"][0]["scores"]["match"]["value"] = value
                self.read(record)
        self.plain.write_text(json.dumps(fixture()).replace('"value": "I"', '"value":"C","value":"I"'))
        with self.assertRaises(ValueError):
            read_inspect(self.plain, "match")

    def test_reject_inconsistent_archive(self):
        self.archive.write_bytes(b"malformed")
        with self.assertRaises(ValueError):
            read_inspect(self.archive, "match")
        self.pack(fixture(), member_id="wrong")
        with self.assertRaises(ValueError):
            read_inspect(self.archive, "match")
        summaries = fixture()["samples"]
        summaries[0]["scores"]["match"]["value"] = "C"
        self.pack(fixture(), summaries=summaries)
        with self.assertRaises(ValueError):
            read_inspect(self.archive, "match")
        with warnings.catch_warnings(), zipfile.ZipFile(self.archive, "a") as z:
            warnings.simplefilter("ignore", UserWarning)
            z.writestr("summaries.json", json.dumps(fixture()["samples"]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read_inspect(self.archive, "match")

    def test_respect_size_limits(self):
        self.pack(fixture())
        for setting in ("_FILE_BYTES", "_MEMBER_BYTES", "_EXPANDED_BYTES", "_MAX_ENTRIES"):
            with self.subTest(setting=setting), patch.object(inspect_logs, setting, 1):
                with self.assertRaises(ValueError):
                    read_inspect(self.archive, "match")
