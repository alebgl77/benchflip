"""Check the public audit API against direct rescoring of every retained panel."""

import random
import unittest
from collections import Counter
from itertools import combinations
from unittest.mock import patch

from benchflip.engine import audit
from benchflip.table import from_rows, read


def panels(raw, cap):
    """Enumerate by the retained tasks, without sorting any per-task gains."""
    tasks = set(raw)
    for n in range(1, len(tasks) + 1):
        for kept in combinations(raw, n):
            omitted = frozenset(tasks.difference(kept))
            if cap is not None:
                used = Counter(raw[t][0] for t in omitted)
                if any(v > cap for v in used.values()):
                    continue
            totals = {name: sum(raw[t][1][name] for t in kept) for name in raw[kept[0]][1]}
            yield omitted, totals


def winning_names(totals, lower):
    best = (min if lower else max)(totals.values())
    return sorted(k for k, v in totals.items() if v == best)


def valid_locks(tasks, unsafe):
    for size in range(len(tasks) + 1):
        plans = [set(x) for x in combinations(tasks, size)
                 if all(omitted.intersection(x) for omitted in unsafe)]
        if plans:
            return plans
    raise AssertionError("Keeping every task must preserve the original decision")


def hundredths(x):
    return ("-" if x < 0 else "") + f"{abs(x) // 100}.{abs(x) % 100:02}"


class EngineOracleTests(unittest.TestCase):
    def check_case(self, raw, table, outcomes, options):
        lower, ties, budget = options["lower"], options["ties_fail"], options["budget"]
        result = audit(table, **options, locks=True)
        totals = outcomes[frozenset()]
        leaders = winning_names(totals, lower)
        self.assertEqual(result["totals"], totals)
        self.assertEqual(result["leaders"], leaders)
        if len(leaders) != 1:
            self.assertEqual(result["status"], "baseline_tie")
            self.assertIsNone(result["stable"])
            self.assertIsNone(result["minimum"])
            return

        leader = leaders[0]
        self.assertEqual(result["status"], "exact")
        self.assertEqual(set(result["opponents"]), set(totals) - {leader})
        unsafe = set()
        for opponent, details in result["opponents"].items():
            gaps = {s: (score[opponent] - score[leader] if lower
                        else score[leader] - score[opponent]) for s, score in outcomes.items()}
            bad = {s for s, gap in gaps.items() if gap < 0 or (ties and gap == 0)}
            unsafe.update(bad)
            self.assertEqual(details["gap"], gaps[frozenset()])
            self.assertEqual(details["worst_remaining_gap"],
                             min(g for s, g in gaps.items() if len(s) <= budget))
            self.assertEqual(details["minimum"], min(map(len, bad), default=None))
            if bad:
                self.assertIn(frozenset(details["witness"]), bad)
                self.assertEqual(len(details["witness"]), details["minimum"])
            else:
                self.assertIsNone(details["witness"])

        self.assertEqual(result["minimum"], min(map(len, unsafe), default=None))
        if unsafe:
            example = frozenset(result["witness"])
            self.assertIn(example, unsafe)
            self.assertEqual(len(result["witness"]), result["minimum"])
            self.assertEqual(result["remaining_totals"], outcomes[example])
            self.assertEqual(result["remaining_leaders"], winning_names(outcomes[example], lower))
        bounded = [s for s in unsafe if len(s) <= budget]
        self.assertEqual(result["stable"], not bounded)
        plans = valid_locks(raw, bounded)
        protection = result["protection"]
        self.assertEqual(protection["status"], "exact")
        self.assertEqual(protection["minimum"], len(plans[0]))
        self.assertEqual(protection["count"], len(plans))
        self.assertIn(set(protection["example"]), plans)
        self.assertEqual(protection["mandatory"], sorted(set.intersection(*plans)))
        self.assertEqual(protection["possible"], sorted(set.union(*plans)))

    def test_exhaustive_graded_panels(self):
        rng = random.Random(891265)
        for i in range(100):
            n = rng.randint(1, 7)
            names = list("ZYXWV")[:rng.randint(2, 5)]
            decimals = i % 2 == 0
            raw = {f"q{t}": (rng.choice("pqr"), {s: rng.randint(-4, 4) for s in names})
                   for t in reversed(range(n))}
            # A shared offset forces the graded path without changing any rankings.
            for name in names:
                raw["q0"][1][name] += 10
            render = hundredths if decimals else str
            rows = [[group, task, *(render(v) for v in scores.values())]
                    for task, (group, scores) in raw.items()]
            table = from_rows(["group", "task", *names], rows)
            self.assertFalse(table.binary)
            self.assertEqual(table.scale, 100 if decimals else 1)
            cap = rng.choice([None, None, 0, 1, 2, n + 1])
            outcomes = dict(panels(raw, cap))
            budget = rng.randrange(n)
            for lower in (False, True):
                for ties_fail in (False, True):
                    options = dict(cap=cap, lower=lower, budget=budget, ties_fail=ties_fail)
                    with self.subTest(case=i, **options):
                        self.check_case(raw, table, outcomes, options)

    def test_decimal_alignment_and_extreme_precision(self):
        # Pair of rows with cancellation at the 60th decimal. JSON key order varies.
        payload = ('[{"task":"a","A":1e60,"B":1e-60},'
                   '{"B":0,"A":-1e60,"task":"b"}]')
        with patch("pathlib.Path.read_bytes", return_value=payload.encode()):
            table = read("scores.json")
        self.assertEqual(table.scale, 10 ** 60)
        self.assertEqual(table.groups, ("all", "all"))
        result = audit(table, budget=1, locks=True)
        self.assertEqual(result["leaders"], ["B"])
        self.assertEqual(result["totals"], {"A": 0, "B": 1})
        self.assertEqual(result["opponents"]["A"]["worst_remaining_gap"], 1 - 10 ** 120)
        self.assertEqual(result["protection"]["mandatory"], ["b"])

    def test_invalid_rows_and_keys(self):
        for payload in (
            '[{"task":"x","A":1,"A":1,"B":0}]',
            '[{"task":"x","A":1,"B":true}]',
            '[{"task":"x","A":1,"B":null}]',
            '[{"task":"x","A":1,"B":0},{"task":"y","A":1,"C":0}]',
            '[{"task":"x","A":1,"B":0},{"task":"x","A":1,"B":0}]',
            '[{"task":"x","A":1,"B":1e-61}]',
            '[{"task":"x","A":1,"B":1e99999999999999999999999999}]',
        ):
            with self.subTest(payload=payload), patch("pathlib.Path.read_bytes",
                                                     return_value=payload.encode()):
                with self.assertRaises(ValueError):
                    read("scores.json")

    def test_longer_witness_can_require_an_extra_lock(self):
        # Omitting a alone, or omitting b and c together, reverses the lead.
        header = ["task", "group", "A", "B"]
        rows = [("a", "x", 6, 0), ("b", "y", 3, 0),
                ("c", "y", 3, 0), ("d", "z", 0, 7)]
        table = from_rows(header, rows)
        full = audit(table, budget=2, locks=True)
        self.assertEqual(full["minimum"], 1)
        self.assertEqual(full["protection"]["minimum"], 2)
        self.assertEqual(full["protection"]["count"], 2)
        self.assertEqual(full["protection"]["mandatory"], ["a"])
        capped = audit(table, budget=2, cap=1, locks=True)
        self.assertEqual(capped["protection"]["possible"], ["a"])
        self.assertEqual(capped["protection"]["minimum"], 1)

    def test_graded_limit_does_not_invalidate_primary_decision(self):
        rows = [[str(i), "2", "0"] for i in range(18)] + [["outlier", "0", "33"]]
        result = audit(from_rows(["task", "A", "B"], rows), budget=9, locks=True)
        self.assertEqual(result["minimum"], 2)
        self.assertFalse(result["stable"])
        self.assertEqual(result["protection"]["status"], "limit")
        for key in ("minimum", "count", "mandatory", "possible", "example"):
            self.assertIsNone(result["protection"][key])


if __name__ == "__main__":
    unittest.main()
