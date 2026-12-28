"""Fast checks on the study design. No external files required."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1] / 'research'
sys.path.insert(0, str(HERE))
from agents import select
from cohorts import compare, from_rows


class StudyTests(unittest.TestCase):
    def test_strict_and_grouped(self):
        def pair(group):
            return compare(from_rows(['task', 'group', 'A', 'B'], [
                ['a', 'g', 1, 0], ['b', group, 1, 0], ['c', 'x', 0, 1]]))
        self.assertIsNone(pair('g')['minimum'])
        self.assertEqual(pair('g')['unrestricted'], 1)
        self.assertEqual(pair('y')['minimum'], 2)
        self.assertEqual(pair('y')['witnesses'], 1)

    def test_tied_leaders_keep_lower_pairs(self):
        t = from_rows(['task', 'group', 'A', 'B', 'C'], [
            ['a', 'x', 1, 1, 0], ['b', 'y', 0, 1, 1], ['c', 'z', 1, 0, 0]])
        result = compare(t)
        self.assertIsNone(result['leader'])
        self.assertEqual((result['ties'], result['eligible']), (1, 2))

    def test_complete_run_filter(self):
        def row(run, task, agent='A', score='1'):
            return dict(run_id=run, task_id=task, agent_name=agent,
                        model_name='m', reasoning_effort='default', score=score)
        tasks, cols, excluded = select([
            row('valid','a'), row('valid','b'), row('short','a'),
            row('dup','a'), row('dup','a'), row('mixed','a'), row('mixed','b','B'),
            row('bad','a'), row('bad','b',score='0.5')])
        self.assertEqual((tasks, len(cols), excluded), (['a','b'], 1, 4))

    def test_study_denominators(self):
        for file, count in (('cohorts', 31), ('agents', 27)):
            results = json.loads((HERE / (file+'.json')).read_bytes())
            self.assertEqual(len(results), count)
            for r in results.values():
                n = r['systems']
                self.assertEqual(r['eligible'] + r['ties'], n*(n-1)//2)
                self.assertEqual(r['two_open'] + r['resolved_by_counts'], r['one'])
                self.assertLessEqual(r['two_flips'], r['unrestricted'])
                self.assertLessEqual(r['unrestricted'], r['one'])
                self.assertLessEqual(r['threshold_flips'], r['threshold_possible'])
                self.assertLessEqual(r['two_open'], r['two_answers'])
                self.assertLessEqual(r['two_start_bytes'], r['two_end_bytes'])
                if r['leader'] is not None:
                    self.assertEqual(r['status']=='vulnerable', r['minimum']==2)
