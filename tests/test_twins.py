"""Two synthetic witnesses must realize opposite *leaderboard* conclusions.

Generate public packets from exhaustive tiny raw worlds, independently of
the packet evaluator. Re-score the retained rows for each permitted deletion.
"""
import unittest
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations, product
from pathlib import Path

from oneticket.engine import audit
from oneticket.table import from_rows, read
from oneticket.verdict import answer, publish, twins


NAMES = ["Z", "A", "B"]
FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "verified.csv"


def leader(aggregates):
    scores = list(map(sum, zip(*(g["passes"] for g in aggregates))))
    return scores.index(max(scores)) if scores.count(max(scores)) == 1 else None


def rescore(rows, first, budget):
    """Return every challenger that can strictly overtake the original leader."""
    winners = set()
    for k in range(min(len(rows)-1, budget)+1):
        for dropped in combinations(range(len(rows)), k):
            if len({rows[i][0] for i in dropped}) < k:
                continue
            keep = [row for i, (_,row) in enumerate(rows) if i not in dropped]
            totals = list(map(sum,zip(*keep)))
            winners.update(j for j,v in enumerate(totals) if v > totals[first])
    return winners


def differs(matrix, group, first, col):
    return any(values[first] > values[col] for key,values in matrix if key == group)


class TwinOracle(unittest.TestCase):
    def check_twins(self, packet, tiny=True):
        public = deepcopy(packet)
        obj = twins(packet)
        self.assertEqual(packet, public)
        self.assertIs(obj["synthetic"], True)
        self.assertEqual(obj["budget"], public["budget"])
        self.assertEqual(obj["systems"], public["systems"])
        self.assertEqual(obj["changed_cells"], 2)
        self.assertEqual(len(obj["groups"]),len(public["groups"]))
        names = public["systems"]
        first = leader(public["groups"])
        pivot = obj["pivot"]
        rival = names.index(pivot["rival"])
        self.assertNotEqual(rival,first)
        self.assertFalse(any(a["rival"] == pivot["rival"] and a["group"] == pivot["group"]
                             for a in public["answers"]))
        changes = []
        matrices = {"stable": [], "vulnerable": []}
        for spec,g in zip(public["groups"],obj["groups"]):
            self.assertEqual(set(g), {"name","stable","vulnerable"})
            self.assertEqual(g["name"],spec["name"])
            for state in matrices:
                self.assertEqual(len(g[state]),spec["rows"])
                for bits in g[state]:
                    self.assertEqual(len(bits),len(names))
                    self.assertLessEqual(set(bits),{"0","1"})
                    matrices[state].append((spec["name"], tuple(map(int,bits))))
                self.assertEqual([col.count("1") for col in zip(*g[state])],spec["passes"])
            for left,right in zip(g["stable"],g["vulnerable"]):
                for j,(a,b) in enumerate(zip(left,right)):
                    if a != b:
                        changes.append((g["name"],j,a,b))
        self.assertCountEqual(changes, [(pivot["group"],rival,"1","0"),
                                        (pivot["group"],rival,"0","1")])
        for state,rows in matrices.items():
            for fact in public["answers"]:
                value = differs(rows,fact["group"],first,names.index(fact["rival"]))
                self.assertIs(value,fact["yes"])
            self.assertEqual(differs(rows,pivot["group"],first,rival),state=="vulnerable")
            if tiny:
                current = rescore(rows,first,public["budget"])
                if state == "stable":
                    self.assertFalse(current)
                else:
                    self.assertIn(rival,current)
        return matrices

    def test_complete_two_group_population_and_partial_answers(self):
        # Enumerate the full population once, retaining the raw outcome
        # of each deletion experiment and each optional question.
        classes = defaultdict(set)
        names = ["g","h"]
        for values in product(product((0,1), repeat=3), repeat=4):
            rows = [(names[i//2],x) for i,x in enumerate(values)]
            totals = tuple(tuple(map(sum,zip(*values[i:i+2]))) for i in (0,2))
            first = leader([{"passes":t} for t in totals])
            if first is None:
                continue
            facts = frozenset((g,j) for g in names for j in range(3)
                              if j != first and differs(rows,g,first,j))
            classes[totals].add((facts,bool(rescore(rows,first,2))))
        checked = Counter()
        for key, worlds in classes.items():
            if len({wins for _,wins in worlds}) < 2:
                continue
            # Only individually ambiguous predicates are answerable.
            available = sorted(set.union(*(set(f) for f,_ in worlds)) -
                               set.intersection(*(set(f) for f,_ in worlds)))
            groups = [dict(name=g,rows=2,passes=list(t)) for g,t in zip(names,key)]
            for choices in product((None,False,True),repeat=len(available)):
                disclosed = {k:b for k,b in zip(available,choices) if b is not None}
                verdicts = {win for facts,win in worlds
                            if all((k in facts)==yes for k,yes in disclosed.items())}
                if len(verdicts) != 2:
                    continue
                packet = dict(format="one-ticket/1",budget=2,systems=NAMES.copy(),groups=groups,
                              answers=[dict(group=g,rival=NAMES[j],yes=b)
                                       for (g,j),b in disclosed.items()])
                self.check_twins(packet)
                checked[len(disclosed)] += 1
        self.assertEqual(checked[0], 90)
        self.assertGreater(checked[1], 0)

    def test_multiple_extra_cells_and_fixed_answers(self):
        # Margin two comes from a single group, so reaching the strict
        # threshold of three requires two more groups for the chosen rival.
        packet = dict(format="one-ticket/1",budget=3,systems=NAMES.copy(),
                      groups=[dict(name="base",rows=2,passes=[0,2,0]),
                              *[dict(name=g,rows=2,passes=[1,1,1]) for g in "abcd"]],
                      answers=[dict(group="c",rival="B",yes=True),
                               dict(group="b",rival="Z",yes=False)])
        self.check_twins(packet)
        packet["budget"]=2
        with self.assertRaises(ValueError):
            twins(packet)
        packet["budget"]=3
        packet["answers"].append(dict(group="a",rival="B",yes=True))
        with self.assertRaises(ValueError):
            twins(packet)

    def test_large_group_and_nonidentical_ambiguous_counts(self):
        packet = dict(format="one-ticket/1",budget=3,systems=["A","Z"],
                      groups=[dict(name="base",rows=3,passes=[3,0]),
                              dict(name="other",rows=2,passes=[1,1]),
                              dict(name="pivot",rows=4,passes=[2,3])],answers=[])
        self.check_twins(packet)
        packet["groups"][2]["rows"]=500001
        with self.assertRaises(ValueError):
            twins(packet)

    def test_swe_worlds_are_not_measurements(self):
        original = read(FIXTURE)
        before = publish(original,6)
        worlds = self.check_twins(before,tiny=False)
        actual_rows = Counter(zip(original.groups,zip(*original.columns)))
        for state,rows in worlds.items():
            self.assertNotEqual(Counter(rows),actual_rows)
            synthetic = from_rows(["task","group",*original.names],
                                  [[f"fake-{i}",g,*row] for i,(g,row) in enumerate(rows)])
            result = audit(synthetic,budget=6,cap=1)
            self.assertEqual(result["stable"],state=="stable")
            if state=="vulnerable":
                self.assertEqual(result["minimum"],6)
        actual = answer(original,before)
        self.assertTrue(actual["answers"][0]["yes"])
        with self.assertRaises(ValueError):
            twins(actual)


if __name__=="__main__":
    unittest.main()
