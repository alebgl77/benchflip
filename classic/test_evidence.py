import itertools
import json
import math
from pathlib import Path
import tempfile
import unittest
from collections import Counter
import audit
import four
import repeat_check
import solve
import switch

class Results(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v=solve.load('Verified')
        cls.m=solve.load('Multilingual')
        cls.ev=solve.load('evidence')
        cls.cert=solve.load('switch')

    def test_full(self):
        for d in (self.v,self.m):
            audit.validate(d)
        self.assertEqual(audit.counts(self.v),[384,379,379,378,364,364,357,354,350,333,281])
        self.assertEqual(audit.counts(self.m),[218,216,212,209,206,202,201,200,194,177,119])

    def test_exact_search(self):
        self.assertEqual(audit.report(),self.ev)
        self.assertEqual(self.ev['Verified']['panel']['search']['6']['subsets'],0)
        self.assertEqual(self.ev['Verified']['panel']['search']['7']['subsets'],2879)
        self.assertEqual(self.ev['Multilingual']['panel']['search']['6']['subsets'],3)

    def test_witness(self):
        for d in (self.v,self.m):
            p=self.ev[d['bench']]['panel']
            keys=p['selected']
            self.assertEqual(len(keys),len(set(map(solve.project,keys))))
            for i,j in itertools.permutations(range(11),2):
                self.assertTrue(any(d['tickets'][k][i]+d['tickets'][k][j]=='10' for k in keys))
            for i in range(11):
                self.assertEqual(p['scenarios'][i]['scores'].count(p['equal']),1)

    def test_intersection(self):
        self.assertEqual(switch.certificate(self.v),self.cert)
        x=self.cert
        groups=[set(self.v['tickets'])-set(x['fixed'])-{s['ticket'] for s in x['variants'] if s!=q}
                for q in x['variants']]
        self.assertEqual(len(set.intersection(*groups)),490)
        for group in groups:
            self.assertEqual(len(group),491)
            self.assertEqual(Counter(map(solve.project,group)),x['quotas'])
        for i,g in enumerate(groups):
            wins=[sum(int(self.v['tickets'][k][j]) for k in g) for j in range(11)]
            self.assertEqual(wins,x['variants'][i]['scores'])
            self.assertEqual(wins[i],378)
            self.assertEqual(sorted(wins,reverse=True)[1:4],[377]*3)

    def test_project_holdout(self):
        for board,count in [('Verified',103),('Multilingual',110)]:
            p=self.ev[board]['panel']
            self.assertEqual(p['other_projects']['directions'],count)
            self.assertEqual(p['remaining']['directions'],110)

    def test_count_all_switches(self):
        result = four.bound(self.v)
        self.assertEqual(result['maximum_core'], 490)
        self.assertEqual(result['scope'], 'any_four')
        self.assertEqual(result['choices_by_group'], {'django__django':30})
        self.assertEqual(result['fixed_sets_per_choice'], 115)
        self.assertEqual(result['constructions'], 3450)
        self.assertEqual(four.bound(self.v, False)['constructions'], 231840)
        self.assertEqual(four.bound(self.m)['status'], 'bound_not_reached')

    def test_indispensable_pivot(self):
        rows = self.v['tickets']
        groups = [set(solve.project(t) for t,p in rows.items() if p.startswith(s)) for s in four.PIVOTS]
        self.assertEqual(set.intersection(*groups), {'django__django'})
        self.assertEqual([t for t,p in rows.items() if solve.project(t)=='django__django'
                          and p.startswith('1000')], ['django__django-12406'])

    def test_counter_vs_small_exhaustive_search(self):
        systems = [{'name':s} for s in 'ABCD']
        for extra in ([], ['1000','1100','1010'], ['0100','0010','1111','1110'],
                      ['1111','1111','0100','1100','0001','0111']):
            table = {f'g-{i}':row for i,row in enumerate(list(four.PIVOTS)+extra)}
            d = dict(systems=systems,tickets=table)
            result = four.bound(d)
            ways = 0
            for core in itertools.combinations(table, result['upper_bound']):
                left = set(table)-set(core)
                if len(set(audit.counts(d,left))) == 1:
                    ways += math.prod(sum(table[t]==s for t in left) for s in four.PIVOTS)
            self.assertEqual(result['constructions'],ways)

    def test_counter_rejects_ambiguous_cohort(self):
        d = dict(systems=[{'name':s} for s in 'ABCDE'],tickets={'t-1':'11111'})
        with self.assertRaisesRegex(ValueError,'tie at the fourth'):
            four.bound(d)

    def test_directed_pair(self):
        table=self.v['tickets']
        self.assertEqual(sum(x[1:3]=='01' for x in table.values()),28)
        self.assertEqual(sum(x[1:3]=='10' for x in table.values()),28)

    def test_removal_distribution_independent_dp(self):
        # Only the top three can have a unique win. System 4 starts at 378 and can
        # at best tie the original leader, who keeps at least 378 after six drops.
        ways=[Counter() for _ in range(7)]
        ways[0][(0,0,0)]=1
        for row in self.v['tickets'].values():
            i,j,k=map(int,row[:3])
            for t in range(6,0,-1):
                for (a,b,c),n in ways[t-1].items():
                    ways[t][a+i,b+j,c+k]+=n
        other=[0,0]
        for (a,b,c),n in ways[6].items():
            if 379-b>max(384-a,379-c): other[0]+=n
            if 379-c>max(384-a,379-b): other[1]+=n
        self.assertEqual(sum(ways[6].values()),math.comb(500,6))
        self.assertEqual(other,[473304,592059])
        self.assertEqual(sum(other),self.ev['Verified']['rotation']['exactly_one_challenger'])

    def test_three_way(self):
        x=self.ev['Verified']['rotation']
        sets=[]
        for r in x['scenarios']:
            excluded=set(x['fixed']+[r['omit']])
            self.assertEqual(len(excluded),6)
            self.assertEqual(r['scores'].index(379),r['target'])
            sets.append(set(self.v['tickets'])-excluded)
        self.assertEqual(len(set.intersection(*sets)),492)
        self.assertTrue(all(len(a&b)==493 for a,b in itertools.combinations(sets,2)))

    def test_mmlu_sensitivity(self):
        self.assertEqual(repeat_check.summary(solve.load('repeats')['items']),
                         dict(eligible_items=273,panels=23230,repeat_all_16_cells=4227))

    def test_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'matrix.csv'
            p.write_text("task,A,B\n1,1,1\n2,1,0\n3,0,1\n4,1,0\n")
            self.assertEqual(next(audit.minimum_pair_removals(audit.read_csv(p)))['removals'],2)
            p.write_text("task,A,B\n1,1,1\n2,1,0\n")
            self.assertIsNone(next(audit.minimum_pair_removals(audit.read_csv(p)))['removals'])
            for s in ("task,A,A\n1,1,0","task,A,B\n1,1,1\n1,1,0","task,A,B\n1,1,"):
                p.write_text(s)
                with self.assertRaises(ValueError):
                    audit.read_csv(p)

    def test_small_enumeration_vs_combinations(self):
        # Independent brute force for toy catalogues.
        for width in (3,4):
            patterns=[''.join(r) for r in itertools.product('01',repeat=width)][1:-1]
            buckets={s:[s] for s in patterns}
            feasible=set()
            for rows in itertools.combinations(patterns,width):
                cols=list(zip(*rows))
                if all(any(a>b for a,b in zip(l,r)) for l,r in itertools.permutations(cols,2)):
                    feasible.add(tuple(sorted(rows)))
            found=[tuple(sorted(x)) for x in solve.search(buckets,width,[0]*(width+1))]
            self.assertEqual(len(found),len(set(found)))
            self.assertEqual(set(found),feasible)

if __name__=='__main__':unittest.main()
