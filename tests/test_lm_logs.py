"""Synthetic lm-eval exports, including two filters and a limited roster."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from benchflip.lm_logs import read_lm


def _sha(data):
    return hashlib.sha256(data.encode()).hexdigest()


class LMLogsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.samples = Path(tmp.name) / "samples.jsonl"
        self.summary = Path(tmp.name) / "results.json"
        self.rows = [
            {"doc_id": i, "metrics": ["acc"], "filter": name, "acc": float(i == 1),
             "doc_hash": _sha(f"d{i}"), "target_hash": _sha(f"t{i}"),
             "prompt_hash": _sha(f"p{i}")}
            for name in ("none", "alternate") for i in (3, 1, 2)
        ]
        self.rows[3]["acc"] = 1
        self.score = {"acc,none": 1 / 3, "acc,alternate": 2 / 3, "sample_len": 3,
                      "acc_stderr,none": "N/A"}
        self.config = {"task": "demo", "dataset_name": "example",
                       "metric_list": [{"metric": "acc", "aggregation": "mean"}]}
        self.result = {
            "results": {"demo": self.score},
            "configs": {"demo": self.config},
            "n-samples": {"demo": {"original": 10, "effective": 3}},
            "versions": {"demo": 1.0}, "n-shot": {"demo": 0},
            "higher_is_better": {"demo": {"acc": True}},
        }
        self.sign()

    def sign(self):
        inputs = "".join(r["doc_hash"] + r["prompt_hash"] + r["target_hash"]
                         for r in self.rows)
        self.result["task_hashes"] = {"demo": _sha(inputs)}

    def read(self, name="none"):
        self.samples.write_text("".join(json.dumps(r) + "\n" for r in self.rows),
                                encoding="utf-8")
        self.summary.write_text(json.dumps(self.result), encoding="utf-8")
        return read_lm(self.samples, self.summary, "demo", "acc", name)

    def test_selects_by_id_and_filter(self):
        self.assertEqual(self.read(), {"1": 1, "2": 0, "3": 0})
        self.assertEqual(self.read("alternate"), {"1": 1, "2": 0, "3": 1})
        with self.assertRaisesRegex(ValueError, "filter"):
            self.read("missing")

    def test_alignment_signatures_exclude_prompt_and_model(self):
        before = self.read()
        self.result["model_name"] = "other"
        for r in self.rows:
            r["prompt_hash"] = _sha("other")
        self.sign()
        after = self.read()
        self.assertEqual(after.hashes, before.hashes)
        self.assertEqual(after.hashes["1"], _sha("d1"))
        self.assertEqual(after.targets["1"], _sha("t1"))
        self.assertEqual(after.metadata, before.metadata)
        self.config["dataset_name"] = "another"
        self.assertNotEqual(self.read().metadata, before.metadata)

    def test_input_hash_covers_order_and_other_filters(self):
        self.rows.reverse()
        with self.assertRaisesRegex(ValueError, "task hash"):
            self.read()
        self.rows.reverse()
        self.rows[-1]["prompt_hash"] = _sha("other")
        with self.assertRaisesRegex(ValueError, "task hash"):
            self.read()

    def test_native_filenames_identify_the_same_task_and_export(self):
        when = "2026-03-01T04-05-06.123456"
        self.samples = self.samples.with_name(f"samples_demo_{when}.jsonl")
        self.summary = self.summary.with_name(f"results_{when}.json")
        self.assertEqual(len(self.read()), 3)
        self.summary = self.summary.with_name("results_2026-03-01T04-05-07.json")
        with self.assertRaisesRegex(ValueError, "timestamps"):
            self.read()
        self.samples = self.samples.with_name(f"samples_other_{when}.jsonl")
        with self.assertRaisesRegex(ValueError, "different task"):
            self.read()

    def test_rejects_mixed_targets_even_after_rehash(self):
        self.rows[-1]["target_hash"] = _sha("other")
        self.sign()
        with self.assertRaisesRegex(ValueError, "target"):
            self.read()

    def test_invalid_sample_records(self):
        for key, bad in [
            ("doc_id", -1), ("doc_id", "3"), ("doc_id", True), ("doc_id", 10),
            ("doc_id", 2), ("filter", "unknown"), ("filter", []),
            ("metrics", []), ("metrics", "acc"), ("metrics", ["acc", "acc"]),
            ("acc", 0.5), ("acc", -1), ("acc", "0"), ("acc", False),
            ("acc", float("nan")), ("acc", None), ("doc_hash", "bad"),
            ("task", "other"), ("model_name", "other"), ("run_id", "other"),
        ]:
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                self.rows[0][key] = bad
                try:
                    self.read()
                finally:
                    self.rows[0] = self.rows[3] | {"filter": "none", "acc": 0}

    def test_missing_other_filter_row_even_after_rehash(self):
        self.rows.pop()
        self.sign()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.read()

    def test_invalid_summary(self):
        for obj, key, bad in [
            (self.score, "acc,none", 0.33), (self.score, "acc,alternate", 1),
            (self.score, "acc,none", "0.3333333333333333"),
            (self.score, "sample_len", 2), (self.config, "task", "wrong"),
            (self.result["n-samples"]["demo"], "effective", 2),
            (self.result["n-samples"]["demo"], "original", True),
            (self.config["metric_list"][0], "aggregation", "median"),
            (self.result["higher_is_better"]["demo"], "acc", False),
            (self.result, "task_hashes", {}), (self.result, "configs", None),
        ]:
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                old, obj[key] = obj[key], bad
                try:
                    self.read()
                finally:
                    obj[key] = old

    def test_bad_json_does_not_echo_private_data(self):
        self.read()
        for text in ['{"secret":"x","secret":"y"}', '{"secret":', '[]', '\n']:
            self.samples.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError) as caught:
                read_lm(self.samples, self.summary, "demo", "acc", "none")
            self.assertNotIn("secret", str(caught.exception))

    def test_standard_mean_can_be_implicit(self):
        del self.config["metric_list"]
        self.assertEqual(len(self.read()), 3)
