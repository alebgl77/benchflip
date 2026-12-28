"""Enumerate all ordered pairs of binary columns with a strict initial lead."""
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research'))
from witnesses import bounds


class WitnessBounds(unittest.TestCase):
    def test_exact_extrema(self):
        for sizes in [(1, 2, 2), (2, 2, 2), (2, 3, 2), (3, 2, 3), (4, 1, 1)]:
            group = [i for i, size in enumerate(sizes) for _ in range(size)]
            n = len(group)
            possible = defaultdict(set)
            vectors = list(product((0, 1), repeat=n))
            by_k = {k: [ids for ids in combinations(range(n), k)
                        if len({group[i] for i in ids}) == k] for k in range(2, n)}
            for a, b in product(vectors, repeat=2):
                gap = sum(a) - sum(b)
                if gap <= 0:
                    continue
                triples = tuple((size, sum(x for i, x in enumerate(a) if group[i] == g),
                                 sum(x for i, x in enumerate(b) if group[i] == g))
                                for g, size in enumerate(sizes))
                count = sum(sum(a[i] - b[i] for i in ids) > gap
                            for ids in by_k.get(gap + 1, []))
                possible[triples].add(count)
            for triples, counts in possible.items():
                self.assertEqual(bounds(triples), (min(counts), max(counts)))
            if sizes == (1, 2, 2):
                self.assertEqual(possible[((1,1,0), (2,1,1), (2,1,1))], {0, 1, 3})

    def test_bad_counts(self):
        for bad in ([], [(1, 2, 0)], [(1, True, 0)], [(2, 1, 1)]):
            with self.assertRaises(ValueError):
                bounds(bad)
