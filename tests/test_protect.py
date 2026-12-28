"""Compare the protection DP to complete enumeration on small tables."""

from collections import Counter
from itertools import combinations
from math import comb
import random
import unittest
from unittest.mock import patch

from oneticket.protect import protect


def brute_force(tasks, groups, differences, budget, cap, ties_fail):
    """Enumerate every allowable omission, then every protection by size.

    Directly rescore the remaining tasks instead of using the positive-loss
    formula. Intersecting the resulting violation sets is necessary and
    sufficient for protection.
    """
    ids = range(len(tasks))
    bad = []
    for r in range(budget + 1):
        for omit in combinations(ids, r):
            used = Counter(groups[i] for i in omit)
            if cap is not None and any(n > cap for n in used.values()):
                continue
            gaps = [sum(v[i] for i in ids if i not in omit) for v in differences.values()]
            if any(g < 0 or (ties_fail and g == 0) for g in gaps):
                bad.append({tasks[i] for i in omit})
    for r in range(len(tasks) + 1):
        plans = [set(lock) for lock in combinations(tasks, r)
                 if all(not violation.isdisjoint(lock) for violation in bad)]
        if plans:
            return plans
    raise AssertionError("locking every row must preserve the baseline")


class ProtectionTests(unittest.TestCase):
    def test_exhaustive_reference(self):
        rng = random.Random(792418)
        for trial in range(180):
            n = rng.randint(2, 8)
            tasks = [f"q{i}" for i in range(n)]
            groups = [rng.choice("ABC") for _ in tasks]
            leader = [rng.randrange(2) for _ in tasks]
            leader[0] = 1
            vectors = {}
            for j in range(rng.randint(1, 5)):
                passes = set(rng.sample(range(n), rng.randrange(sum(leader))))
                vectors[str(j)] = [a - int(i in passes) for i, a in enumerate(leader)]
            budget = rng.randrange(n)
            cap = rng.choice([0, 1, 2, 3, None, n + 1])
            for ties_fail in (False, True):
                args = (tasks, groups, vectors, budget, cap, ties_fail)
                with self.subTest(trial=trial, ties_fail=ties_fail):
                    plans = brute_force(*args)
                    actual = protect(*args)
                    self.assertEqual(actual["status"], "exact")
                    self.assertEqual(actual["minimum"], len(plans[0]))
                    self.assertEqual(actual["count"], len(plans))
                    self.assertIn(set(actual["example"]), plans)
                    self.assertEqual(actual["mandatory"], sorted(set.intersection(*plans)))
                    self.assertEqual(actual["possible"], sorted(set.union(*plans)))

    def test_coincident_constraints_and_row_order(self):
        tasks = list("fedcba")
        groups = list("ABCABC")
        d = [1, 1, 1, 1, -1, -1]
        r = protect(tasks, groups, {"a": d, "b": d}, 3)
        self.assertEqual(r["minimum"], 2)
        self.assertEqual(r["count"], 6)
        self.assertEqual(r["mandatory"], [])
        self.assertEqual(r["possible"], list("cdef"))
        self.assertEqual(r, protect(tasks[::-1], groups[::-1], {"b": d[::-1]}, 3))

    def test_two_rival_overlap(self):
        # Three-bit counts of the Verified leaders, ignoring neutral rows.
        rows = ["100"] * 13 + ["101"] * 16 + ["110"] * 17
        rows += ["011"] * 13 + ["001"] * 12 + ["010"] * 11
        vectors = {str(j): [int(x[0]) - int(x[j]) for x in rows] for j in (1, 2)}
        ids = [f"q{i:03d}" for i in range(len(rows))]
        r = protect(ids, ids, vectors, 6)
        self.assertEqual(r["minimum"], 36)
        self.assertEqual(r["count"], comb(16, 11) * comb(17, 12))
        self.assertEqual(r["mandatory"], ids[:13])
        self.assertEqual(r["possible"], ids[:46])
        self.assertEqual(protect(ids, ids, vectors, 5)["minimum"], 0)
        self.assertEqual(protect(ids, ids, vectors, 5, ties_fail=True)["minimum"], 38)

    def test_group_saturation_and_ties(self):
        tasks = list("abcdef")
        groups = list("aaabbc")
        vectors = {"r": [1, 1, 1, 1, -1, -1]}
        safe = protect(tasks, groups, vectors, 4, 1)
        self.assertEqual(safe, dict(status="exact", minimum=0, count=1, mandatory=[],
                                    example=[], possible=[]))
        strict = protect(tasks, groups, vectors, 4, 1, True)
        self.assertEqual(strict["minimum"], 1)
        self.assertEqual(strict["mandatory"], ["d"])
        self.assertEqual(protect(tasks, groups, vectors, 4, None)["minimum"], 2)

    def test_abstention(self):
        args = (list("abc"), list("abc"), {"r": [1, 1, -1]}, 2)
        limited = protect(*args, max_states=1)
        self.assertEqual(limited["status"], "limit")
        for field in ("minimum", "count", "mandatory", "example", "possible"):
            self.assertIsNone(limited[field])
        for constant, reason in [("_MAX_TRANSITIONS", "transition"), ("_MAX_SECONDS", "time")]:
            with patch("oneticket.protect." + constant, -1):
                r = protect(*args)
                self.assertEqual(r["status"], "limit")
                self.assertIn(reason, r["reason"])

    def test_bad_data(self):
        valid = dict(tasks=["x", "y"], groups=["a", "b"], differences={"m": [1, 0]}, budget=1)
        for change in (
            dict(tasks=["x", "x"]), dict(tasks=["x", " "]), dict(groups=["a"]),
            dict(differences={}), dict(differences={"m": [1]}),
            dict(differences={"m": [1, -1]}), dict(differences={"m": [1, 2]}),
            dict(differences={"m": [True, 1]}), dict(budget=-1), dict(budget=2),
            dict(cap=-2), dict(cap=1.0), dict(max_states=0), dict(ties_fail=1),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                protect(**(valid | change))


if __name__ == "__main__":
    unittest.main()
