"""Offline contracts for the optional WorkBench replay. No upstream rows needed."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

from examples import workbench_check as wb


class WorkBenchTest(unittest.TestCase):
    def test_wrong_archive_is_rejected_before_decompression(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "wrong.csv.gz"
            archive.write_bytes(b"not the pinned bytes")
            with self.assertRaisesRegex(ValueError, "pinned"):
                wb.load(archive)

    def test_pairs_with_one_template_cannot_remove_both(self):
        rows = [("a", "x", 1, 0), ("b", "x", 1, 0), ("c", "y", 0, 1)]
        self.assertEqual(wb.recount(rows), (6, 2, 0))
        rows[1] = ("b", "z", 1, 0)
        self.assertEqual(wb.recount(rows), (7, 2, 1))

    def test_same_totals_opposite_answers(self):
        roster = {str(i): ("test", "x" if i < 10 else "y") for i in range(20)}
        grades = {}
        for task in roster:
            grades[task, "A"] = int(task in {"0", "10"})
            grades[task, "B"] = int(task == "10")

        def check(expected):
            output = io.StringIO()
            with redirect_stdout(output):
                wb.check(roster, grades, False, "test", "A", "B", (20, 2, 1), expected)
            return output.getvalue()

        self.assertIn("-> stable", check((121, 11, 0)))
        grades["10", "B"], grades["11", "B"] = 0, 1
        # Two single removals tie. Paired with a neutral task from the
        # opposite group, they give another eight and nine ties.
        self.assertIn("-> vulnerable", check((121, 19, 1)))
        with self.assertRaisesRegex(ValueError, "recounted"):
            check((121, 11, 0))
        grades["10", "A"] = 0
        with self.assertRaisesRegex(ValueError, "unexpected scores"):
            check((121, 19, 1))
