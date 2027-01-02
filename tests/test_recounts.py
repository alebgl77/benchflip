"""Offline checks using synthetic cases and the bundled Verified table."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.recounts import audit


def request(i, args, name="book_reservation"):
    call = dict(id=i, name=name, arguments=args, requestor="assistant")
    return dict(role="assistant", tool_calls=[call])


def reply(i, error=False):
    return dict(role="tool", id=i, error=error, content="Error: refused" if error else "ok")


class Airline(unittest.TestCase):
    def test_out_of_order_replies_and_failed_write(self):
        a, b = request(1, {"n": 1}), request(2, {"n": 2})
        result = audit.calls([a, b, reply(2, True), reply(1)])
        self.assertEqual(len(result["writes"]), 2)
        self.assertEqual(result["non_error"], audit.calls([a, reply(1)])["writes"])

    def test_ignore_only_call_order_and_object_key_order(self):
        a = request(1, {"x": 3, "y": [1, 2]})
        b = request(2, {"x": 4})
        again = request(3, {"y": [1, 2], "x": 3})
        first = audit.calls([a, b, reply(1), reply(2)])
        second = audit.calls([b, again, reply(3), reply(2)])
        self.assertNotEqual(first["writes"], second["writes"])
        self.assertEqual(first["unordered"], second["unordered"])
        third = audit.calls([a, b, again, reply(1), reply(2), reply(3)])
        self.assertNotEqual(first["unordered"], third["unordered"])
        again["tool_calls"][0]["arguments"]["y"].reverse()
        self.assertNotEqual(first["unordered"],
                            audit.calls([b, again, reply(2), reply(3)])["unordered"])

    def test_missing_duplicate_or_unmatched_messages(self):
        a, r = request(1, {}), reply(1)
        for messages in ([a], [r], [a, a, r], [a, r, r], [a, reply(2)],
                         [a, dict(r, error=True)]):
            with self.subTest(messages=messages), self.assertRaises(ValueError):
                audit.calls(messages)

    def test_empty_lists_do_not_enter_nonempty_comparison(self):
        rows = []
        for i in range(50):
            for trial in range(4):
                messages = [request(1, {"trial": trial}), reply(1)] if i == 0 else []
                rows.append(dict(task_id=str(i), trial=trial, messages=messages,
                                 reward_info={"reward": 1}))
        def files():
            for model in "ABCD":
                yield json.dumps(dict(info={"agent_info": {"llm": model}}, simulations=rows))
        summary = audit.airline(files())["groups"]["pass"]
        self.assertEqual((summary["groups"], summary["nonempty"], summary["nonempty_changed"]),
                         (200, 4, 4))
        rows[0]["trial"] = 1
        with self.assertRaisesRegex(ValueError, "invalid trial"):
            audit.airline(files())


class Rankings(unittest.TestCase):
    def test_february_recount_from_the_bundled_table(self):
        csv_path = Path(__file__).resolve().parents[1] / "examples" / "verified.csv"
        with csv_path.open(encoding="utf8", newline="") as stream:
            header, *rows = csv.reader(stream)
        self.assertEqual(len({row[0] for row in rows}), 500)
        self.assertTrue(set(audit.FLAGGED).issubset({row[0] for row in rows}))
        solved = {name: {r[0] for r in rows if r[i] == "1"} for i, name in enumerate(header[2:], 2)}
        expected = json.loads((audit.HERE / "results.json").read_bytes())
        self.assertEqual(audit.exclusions(solved, audit.FLAGGED), expected["verified"]["2026-02-17"])

    def test_ties_and_reversals_are_separate(self):
        r = audit.exclusions({"a": {"x", "y"}, "b": {"z"}}, ["x", "y"])
        self.assertEqual(r["subsets_by_lead"], {"1": 1, "0": 2, "-1": 1})
        self.assertEqual((r["new_ties"], r["reversals"]), (2, 1))

    def test_only_one_flagged_id_separates_a_tie(self):
        r = audit.exclusions({"a": {"x", "y"}, "b": {"z", "y"}}, ["x", "y"])
        self.assertEqual(r["different_on"], {"a / b": ["x"]})
        self.assertEqual(r["ties_broken"], {"b > a": 2})
        self.assertEqual(r["reversals"], 0)

    def test_id_alignment(self):
        def item(q, passed):
            return json.dumps(dict(question_id=q, hypothesis=q, autoeval_label={"label": passed}))
        a = audit.judgments("\n".join([item("a", True), item("b", True), item("c", False)]))
        b = audit.judgments("\n".join([item("c", True), item("b", False), item("a", False)]))
        result = audit.compare_caps(a, b)
        self.assertEqual(result["reversals"], [["a", "b"]])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit.judgments(item("a", True) + "\n" + item("a", False))
        with self.assertRaisesRegex(ValueError, "different"):
            audit.compare_caps(a, {"a": ("a", True)})
        with self.assertRaisesRegex(ValueError, "strict lead"):
            audit.compare_caps(a, a)

    def test_regrade_requires_unchanged_answers(self):
        ids = sorted(audit.DURATIONS | audit.DISPUTES) + [str(i) for i in range(495)]
        data = "\n".join(json.dumps(dict(question_id=q, hypothesis="same",
                                         autoeval_label={"label": True})) for q in ids)
        with self.assertRaisesRegex(ValueError, "answer changed"):
            audit.memory([data, data.replace("same", "changed", 1), data, data])

    def test_local_input_identity(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "fixture"
            source.write_bytes(b"")
            entry = {"path": "fixture", "sha": "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"}
            self.assertEqual(audit.read_source(entry, Path(tmp)), b"")
            source.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "blob mismatch"):
                audit.read_source(entry, Path(tmp))
