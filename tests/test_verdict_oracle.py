"""Independent checks of what can be inferred from a public score packet.

The oracle partitions all tiny raw matrices by their public statistics. It
re-scores every allowed retained subset, preserving the same omissions across
all systems. It never uses the production bounds to construct a completion.
"""
import csv
import unittest
from collections import defaultdict
from copy import deepcopy
from itertools import combinations, product
from pathlib import Path

from oneticket.table import from_rows
from oneticket.verdict import answer, complete, cost, evaluate, publish


NAMES = ("Zeta", "Alpha", "Beta")
BLOCKS = ("west", "east")
# Rows from the same group are deliberately interleaved.
GROUP_ROWS = (0b0101, 0b1010)


def matrix(columns):
    return from_rows(
        ["task", "group", *NAMES],
        [[f"secret-{i}", BLOCKS[i % 2], *((c >> i) & 1 for c in columns)]
         for i in range(4)],
    )


def classify(values):
    return ("vulnerable" if all(values) else "stable" if not any(values)
            else "undetermined")


def worlds():
    """All 2^(4*3) complete outcomes, grouped by public information only."""
    classes = defaultdict(list)
    for cols in product(range(16), repeat=3):
        totals = [v.bit_count() for v in cols]
        if totals.count(max(totals)) != 1:
            continue
        public = tuple(tuple((c & mask).bit_count() for c in cols) for mask in GROUP_ROWS)
        classes[public].append(cols)
    return classes


def hidden_facts(columns, lead, rivals, budget):
    # Each system is represented by a four-bit success set.
    exclusive = {
        j: {group for group, mask in zip(BLOCKS, GROUP_ROWS)
            if columns[lead] & ~columns[j] & mask}
        for j in rivals
    }
    can_beat = set()
    for omit in range(15):
        if omit.bit_count() > budget or any((omit & g).bit_count() > 1 for g in GROUP_ROWS):
            continue
        retained = [(v & ~omit).bit_count() for v in columns]
        can_beat.update(j for j in rivals if retained[j] > retained[lead])
    return columns, exclusive, can_beat


def depth(boards, cells):
    """Try every branching decision. Only a split giving new information matters."""
    if len({bool(win) for _, _, win in boards}) == 1:
        return 0
    options = []
    for j, group in cells:
        yes = [b for b in boards if group in b[1][j]]
        no = [b for b in boards if group not in b[1][j]]
        if yes and no:
            others = cells - {(j, group)}
            options.append(1 + max(depth(yes, others), depth(no, others)))
    return min(options)


class VerdictOracle(unittest.TestCase):
    def test_cost_and_hindsight_by_exhaustion(self):
        for public, columns in worlds().items():
            totals = list(map(sum, zip(*public)))
            lead = totals.index(max(totals))
            rivals = [j for j in range(3) if j != lead]
            table = matrix(columns[0])
            packet = publish(table, 2)
            candidates = [hidden_facts(c, lead, rivals, 2) for c in columns]
            cells = set(product(rivals, BLOCKS))
            self.assertEqual(cost(packet)["worst_case_remaining"], depth(candidates, cells))
            if len({bool(win) for _, _, win in candidates}) == 1:
                continue
            # A sufficient subset must distinguish this world from all
            # opposite-verdict worlds. No threshold formula is assumed.
            checked = set()
            for cols, positives, win in candidates:
                signature = frozenset((j,g) for j,g in cells if g in positives[j])
                if signature in checked:
                    continue
                checked.add(signature)
                contrary = [facts for _, facts, other in candidates if bool(other) != bool(win)]
                need = next(r for r in range(len(cells)+1) for subset in combinations(cells,r)
                            if all(any((g in facts[j]) != (g in positives[j]) for j,g in subset)
                                   for facts in contrary))
                minimal = complete(matrix(cols), 2, hindsight=True)
                self.assertEqual(len(minimal["answers"]), need)
                self.assertEqual(evaluate(minimal)["status"], "vulnerable" if win else "stable")

    def test_all_grouped_three_system_boards(self):
        classes = worlds()
        seen = set()
        for public, columns in classes.items():
            totals = list(map(sum, zip(*public)))
            lead = totals.index(max(totals))
            rivals = sorted((j for j in range(3) if j != lead), key=lambda j: -totals[j])
            for k in (0, 1, 2, 3):
                raw = matrix(columns[0])
                packet = publish(raw, k)
                self.assertEqual(packet["answers"], [])
                self.assertEqual(packet["systems"], list(NAMES))
                self.assertEqual({g["name"]: g["passes"] for g in packet["groups"]},
                                 {g: list(a) for g, a in zip(BLOCKS, public)})
                candidates = [hidden_facts(c, lead, rivals, k) for c in columns]
                self.check_node(packet, candidates, totals, lead, rivals, seen)
        self.assertEqual(seen, {"stable", "vulnerable", "undetermined"})

    def check_node(self, packet, candidates, totals, lead, rivals, seen):
        snapshot = deepcopy(packet)
        result = evaluate(packet)
        self.assertEqual(snapshot, packet)
        self.assertEqual(result["leader"], NAMES[lead])
        self.assertEqual(result["rows"], 4)
        self.assertEqual(result["groups"], 2)
        self.assertEqual(result["answers"], len(packet["answers"]))
        status = classify([bool(winners) for _, _, winners in candidates])
        seen.add(status)
        self.assertEqual(result["status"], status)
        reports = {r["name"]: r for r in result["rivals"]}
        self.assertEqual(set(reports), {NAMES[j] for j in rivals})
        expected_question = None
        for j in rivals:
            part = reports[NAMES[j]]
            states = [w[j] for _, w, _ in candidates]
            possible = set.union(*states)
            guaranteed = set.intersection(*states)
            expected = classify([j in winners for _, _, winners in candidates])
            self.assertEqual(part["status"], expected)
            self.assertEqual(part["margin"], totals[lead] - totals[j])
            self.assertEqual(part["threshold"], totals[lead] - totals[j] + 1)
            self.assertEqual(part["lower"], min(map(len, states)))
            self.assertEqual(part["upper"], max(map(len, states)))
            self.assertCountEqual(part["guaranteed"], guaranteed)
            self.assertCountEqual(part["possible"], possible)
            if status == expected == "undetermined" and expected_question is None:
                order = [g["name"] for g in packet["groups"]]
                group = next(g for g in order if g in possible - guaranteed)
                expected_question = dict(group=group, rival=NAMES[j])
        self.assertEqual(result["question"], expected_question)
        if expected_question is None:
            return
        for yes in (True, False):
            group = expected_question["group"]
            j = NAMES.index(expected_question["rival"])
            branch = [item for item in candidates if (group in item[1][j]) == yes]
            self.assertTrue(branch)
            updated = answer(matrix(branch[0][0]), packet)
            self.assertEqual(packet, snapshot)
            self.assertEqual(updated, {**snapshot, "answers": [
                *snapshot["answers"], {**expected_question, "yes": yes}]})
            self.check_node(updated, branch, totals, lead, rivals, seen)

    def test_query_order_and_private_consistency(self):
        rows = [
            ["id0","a",0,1,0], ["id1","b",1,1,1],
            ["id2","b",0,0,0], ["id3","a",1,0,1],
            ["id4","b",0,0,0], ["id5","c",0,1,0],
        ]
        header = ["task", "group", *NAMES]
        table = from_rows(header, rows)
        packet = publish(table, 2)
        self.assertEqual(evaluate(packet)["question"], {"group":"b","rival":"Zeta"})
        first = answer(table, packet)
        self.assertIs(first["answers"][0]["yes"], False)
        self.assertEqual(evaluate(first)["question"], {"group":"a","rival":"Zeta"})
        final = answer(table, first)
        self.assertIs(final["answers"][1]["yes"], True)
        self.assertEqual(evaluate(final)["status"], "vulnerable")
        with self.assertRaises(ValueError):
            answer(table, final)
        changed = deepcopy(rows)
        changed[1][2], changed[2][2] = 0, 1  # same totals, different earlier answer
        with self.assertRaises(ValueError):
            answer(from_rows(header, changed), first)
        changed[2][2] = 0
        with self.assertRaises(ValueError):
            answer(from_rows(header, changed), packet)

    def test_recorded_witness_with_scaled_binary_input(self):
        source = Path(__file__).resolve().parents[1] / "examples" / "verified.csv"
        with source.open(encoding="utf-8", newline="") as stream:
            header, *rows = csv.reader(stream)
        table = from_rows(header, [[r[0],r[1],*(v+".00" for v in r[2:])] for r in rows])
        self.assertEqual(evaluate(publish(table, 5))["status"], "stable")
        packet = publish(table, 6)
        self.assertEqual(evaluate(packet)["question"],
                         {"rival":header[3], "group":"django__django"})
        final = answer(table, packet)
        self.assertTrue(final["answers"][0]["yes"])
        self.assertEqual(evaluate(final)["status"], "vulnerable")
        self.assertEqual(len(final["answers"]), 1)


if __name__ == "__main__":
    unittest.main()
