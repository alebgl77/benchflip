"""Small direct oracles for the four-way switch and aggregate release."""

from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations, product
from math import prod
from pathlib import Path
import random
import unittest

from benchflip import joint
from benchflip.table import from_rows, read


def build(groups):
    return from_rows(["task", "group", "A", "B", "C", "D"],
                     [[f"{g}-{i}", g, *f"{profile:04b}"]
                      for g, values in groups.items() for i, profile in enumerate(values)])


def brute_switches(table):
    """Enumerate every common core, re-score every possible extra ticket.

    No restrictions based on pivot patterns or score gaps. Count all distinct
    choices of four tickets by repository, one per winner in the top four.
    """
    rows = list(zip(*table.columns))
    ids = range(len(rows))
    winners = sorted(range(len(table.names)), key=lambda i: -sum(table.columns[i]))[:4]
    counts = Counter()
    for size in range(len(rows) - 3):
        for core in combinations(ids, size):
            scores = [sum(col[i] for i in core) for col in table.columns]
            choices = defaultdict(Counter)
            for j, row in enumerate(rows):
                if j in core:
                    continue
                after = [a + b for a, b in zip(scores, row)]
                high = max(after)
                if after.count(high) == 1:
                    choices[table.groups[j]][after.index(high)] += 1
            for group in choices.values():
                families = prod(group[i] for i in winners)
                if families:
                    counts[size] += families
    return counts


def parity_rows(odd):
    return [p for p in range(16) if bool(p.bit_count() % 2) == odd]


def reference_triples(values):
    cells = [f"{v:04b}" for v in values]
    result = []
    for omitted in range(4):
        hist = Counter(s[:omitted] + s[omitted + 1:] for s in cells)
        result.append([hist[f"{x:03b}"] for x in range(8)])
    return result


class JointOracle(unittest.TestCase):
    def test_enumerate_every_core(self):
        rng = random.Random(19782)
        cases = [{"g": [1, 2, 4, 8]}, {"g": [1, 2, 4, 8, 8, 8, 12, 10, 14]},
                 {"g": [1, 2, 4, 8], "h": [1, 2, 4, 8]}, {"g": [0, 0, 15]},
                 {"a": [1, 2], "b": [4, 8]}, {"x": [1, 2, 4, 8, 9, 6, 7]}]
        for i in range(95):
            groups = {"a": [1, 2, 4, 8] if i % 2 else [], "b": []}
            n = rng.randint(1, 9 - len(groups["a"]))
            for _ in range(n):
                groups[rng.choice("ab")].append(rng.randrange(16))
            cases.append(groups)
        nonzero = 0
        for case in cases:
            with self.subTest(groups=case):
                table = build(case)
                expected = brute_switches(table)
                totals = [sum(v) for v in table.columns]
                ceiling = len(table.tasks) - max(totals) + min(totals) - 4
                self.assertFalse(any(k > ceiling for k in expected))
                result = joint.observed(table)
                self.assertEqual(result["constructions"], expected[ceiling])
                self.assertEqual(result["example"] is not None, bool(expected[ceiling]))
                released = joint.release(table, reveal=set(table.groups))
                answer = joint.identify(released)
                self.assertEqual(answer["possible_counts"], [expected[ceiling]])
                self.assertEqual(answer["compatible_histograms"], 1)
                nonzero += bool(expected[ceiling])
        self.assertGreater(nonzero, 10)

    def test_outside_competitor(self):
        table = from_rows(["task", "group", "A", "B", "C", "D", "E"],
                          [[f"q{i}", "g", *row] for i, row in enumerate(
                              ("10000", "01000", "00100", "00010", "11111"))])
        self.assertEqual(brute_switches(table)[1], 1)
        self.assertEqual(joint.observed(table)["constructions"], 1)
        self.assertEqual(joint.identify(joint.release(table))["scope"], "top_four")

    def test_even_and_odd_supported_despite_identical_triples(self):
        odd = build({"g": parity_rows(True)})
        even = build({"g": parity_rows(False)})
        release = joint.release(odd)
        self.assertEqual(release["groups"]["g"]["omit"], reference_triples(parity_rows(True)))
        self.assertEqual(joint.release(even), release)
        self.assertEqual(joint.identify(release)["possible_counts"], [0, 1])
        for table, expected in ((even, 0), (odd, 1)):
            self.assertEqual(brute_switches(table)[4], expected)
            exact = joint.identify(joint.release(table, reveal=["g"]))
            self.assertEqual(exact["possible_counts"], [expected])

    def test_endpoint_dp_vs_8192_direct_completions(self):
        # Each group has two completions. Extra balanced singleton rows make
        # pivot multiplicities heterogeneous. Two other rows give full-score
        # gaps (2, 1, 1, 0), so exactly two additional omissions are needed.
        extras = [i % 3 for i in range(13)]
        parts = {f"p{i}": parity_rows(True) + [8, 4, 2, 1] * k
                 for i, k in enumerate(extras)}
        parts["fixed"] = [12, 10]
        release = joint.release(build(parts))
        output = joint.identify(release)
        self.assertEqual(output["compatible_histograms"], 8192)
        self.assertIsNone(output["possible_counts"])
        self.assertIsNone(output["scenarios"])
        # Compute each factor by directly testing every pair of distinct
        # remaining row IDs. Any group yielding four pivots uses the same
        # multiset of patterns, so the count only depends on #odd groups.
        fixed_counts = []
        for n_odd in range(14):
            rows = (parity_rows(True) * n_odd + parity_rows(False) * (13 - n_odd)
                    + [8, 4, 2, 1] * sum(extras) + [12, 10])
            for item in (8, 4, 2, 1):
                rows.remove(item)
            candidates = [tuple(map(int, f"{p:04b}")) for p in rows]
            fixed_counts.append(sum(tuple(x + y for x, y in zip(a, b)) == (2, 1, 1, 0)
                                    for a, b in combinations(candidates, 2)))
        counts = []
        for odd in product((0, 1), repeat=13):
            pivot_choices = sum((n + b) ** 4 for n, b in zip(extras, odd))
            counts.append(pivot_choices * fixed_counts[sum(odd)])
        self.assertEqual((output["minimum"], output["maximum"]), (min(counts), max(counts)))
        self.assertNotEqual(min(counts), max(counts))

    def test_reject_malformed_release(self):
        source = joint.release(build({"g": parity_rows(True)}))
        bad = [None, {}, dict(source, format="wrong"), dict(source, unknown="x"),
               dict(source, systems=["A", "A", "B", "C"]),
               dict(source, systems=["A", "B", "C", None]),
               dict(source, groups={}), dict(source, outside_max=4),
               dict(source, outside_max=True)]
        for value in (None, [1] * 4, [[2] * 7] * 4, [[0] * 8] * 4,
                      [[1000] * 8] * 4, [[-1] * 8] * 4):
            bad.append(dict(source, groups={"g": {"omit": value}}))
        for value in (True, -1, 2, 1.0):
            group = dict(source["groups"]["g"], all_pass=value)
            bad.append(dict(source, groups={"g": group}))
        for value in (True, 1.0, "1", 0, -1):
            alt = deepcopy(source)
            alt["groups"]["g"]["omit"][2][6] = value
            bad.append(alt)
        for i, obj in enumerate(bad):
            with self.subTest(index=i), self.assertRaises(ValueError):
                joint.identify(obj)

    def test_incompatible_joint_despite_valid_lower_margins(self):
        # A signed four-column measure has -1 in 0000, 0 in 1110, +1
        # everywhere else. Every triple is nonnegative and shares all
        # lower-dimensional margins. Repairing 0000 makes 1110 negative.
        hist = reference_triples([p for p in range(1, 16) if p != 14])
        for row in hist:
            row[0] -= 1
            self.assertGreaterEqual(min(row), 0)
        doc = joint.release(build({"g": parity_rows(True)}))
        doc["groups"]["g"]["omit"] = hist
        with self.assertRaisesRegex(ValueError, "nonnegative joint"):
            joint.identify(doc)

    def test_column_indices_must_be_valid_and_distinct(self):
        table = build({"g": parity_rows(True)})
        for selector in ([0, 1, 2, -4], [0, 1, 2, 4], [False, 1, 2, 3],
                         [0, 1, 2, 2], [0, 1, 2]):
            with self.subTest(selector=selector), self.assertRaises(ValueError):
                joint.release(table, indices=selector)

    def test_two_counterfactuals_preserve_all_pairs_and_focal_triples(self):
        table = read(Path(__file__).resolve().parents[1] / "examples" / "verified.csv")
        columns = [*combinations(range(11), 2), *combinations(range(4), 3)]

        def reports(data):
            rows = list(zip(*data.columns))
            return [Counter((g, *(v[i] for i in cols)) for g, v in zip(data.groups, rows))
                    for cols in columns]

        baseline = reports(table)
        original = joint.release(table)
        self.assertEqual(joint.identify(original)["possible_counts"], [0, 3450, 39744])
        self.assertEqual(joint.observed(table)["constructions"], 3450)
        variants = (
            (1, [13112, 15814, 16255, 12273, 14053, 12406, 14376, 16256, 11728, 16560], 0),
            (2, [16642, 15022, 13925, 14140, 11815, 13406, 11964, 15695], 39744),
        )
        for col, suffixes, expected in variants:
            flip = {f"django__django-{suffix}" for suffix in suffixes}
            self.assertTrue(flip <= set(table.tasks))
            rows = []
            for task, group, v in zip(table.tasks, table.groups, zip(*table.columns)):
                new = list(v)
                if task in flip:
                    new[col] = 1 - new[col]
                rows.append([task, group, *new])
            other = from_rows(["task", "group", *table.names], rows)
            self.assertEqual(reports(other), baseline)
            self.assertEqual(joint.release(other), original)
            self.assertEqual(joint.observed(other)["constructions"], expected)


if __name__ == "__main__":
    unittest.main()
