"""Check all archived pair projections and the public/private boundary."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchflip import verdict as v
from benchflip.__main__ import main
from benchflip.engine import audit
from benchflip.table import Table, from_rows, read

ROOT=Path(__file__).resolve().parents[1]


class Publish(unittest.TestCase):
    def test_review_requires_groups_but_classic_audit_does_not(self):
        table = from_rows(["task","A","B"],[["a",1,0],["b",1,0],["c",0,1]])
        self.assertFalse(audit(table, budget=2)["stable"])
        with self.assertRaisesRegex(ValueError, "explicit group"):
            v.publish(table, 2)
        grouped = from_rows(["task","group","A","B"],
                            [["a","all",1,0],["b","all",1,0],["c","all",0,1]])
        self.assertEqual(v.evaluate(v.publish(grouped,2))["status"], "stable")

    def test_policy_sweep(self):
        records=json.loads((ROOT/"research"/"disclosure.json").read_bytes())
        verified=0
        for cohort in ("verified","multilingual"):
            t=read(ROOT/"examples"/(cohort+".csv"))
            data=records[cohort]
            for pair in data["pairs"]:
                if "skip" in pair:
                    continue
                ids=pair["pair"]
                p=Table(tuple(t.names[i] for i in ids),t.tasks,t.groups,
                        tuple(t.columns[i] for i in ids),t.scale,"")
                k=pair["k"]
                original=v.publish(p,k)
                self.assertEqual(v.evaluate(original)["status"],pair["prior"])
                self.assertEqual(v.cost(original)["worst_case_remaining"],pair["worst"])
                for hindsight,key in [(True,"hindsight"),(False,"actual")]:
                    packet=v.complete(p,k,hindsight=hindsight)
                    self.assertEqual(len(packet["answers"]),pair[key])
                    self.assertEqual(v.evaluate(packet)["status"],pair["truth"])
                    self.assertTrue(v.check_source(p,packet)["matches"])
                    if not hindsight:
                        partial=original
                        for _ in range(pair[key]):
                            partial=v.answer(p,partial)
                        self.assertEqual(partial,packet)
                    else:
                        for a in packet["answers"]:
                            less=dict(packet,answers=[b for b in packet["answers"] if b!=a])
                            self.assertEqual(v.evaluate(less)["status"],"undetermined")
                self.assertEqual(audit(p,budget=k,cap=1)["stable"],pair["truth"]=="stable")
                verified+=1
        self.assertEqual(verified,108)

    def test_contract(self):
        t=read(ROOT/"examples"/"verified.csv")
        p=v.publish(t,6)
        self.assertEqual(p,json.loads((ROOT/"review"/"before.json").read_bytes()))
        self.assertEqual(v.cost(p),dict(worst_case_remaining=11,
                                        cells_forced_by_extreme_totals=27,singleton_groups=1))
        q=v.complete(t,6)
        self.assertEqual(q,json.loads((ROOT/"review"/"after.json").read_bytes()))
        self.assertEqual(q["answers"],[dict(group="django__django",rival=t.names[1],yes=True)])
        self.assertEqual(v.complete(t,6,hindsight=True),q)
        self.assertEqual(v.evaluate(q)["status"],"vulnerable")
        q["answers"][0]["yes"]=False
        self.assertEqual(v.evaluate(q)["status"],"undetermined")
        with self.assertRaises(ValueError):
            v.check_source(t,q)
        self.assertEqual(v.evaluate(v.publish(t,5))["status"],"stable")

    def test_cannot_inject_metadata(self):
        t=from_rows(["task","group","<img>","a|b"],[["secret","g",1,0],["z","g",1,1]])
        p=v.publish(t,1)
        md=v.markdown(p)
        for bad in ("<img>","a|b","secret"):
            self.assertNotIn(bad,md)
        self.assertNotIn("secret",json.dumps(p))
        with self.assertRaises(ValueError):
            v.evaluate(dict(p,label="leader"))
        with self.assertRaises(ValueError):
            v.publish(from_rows(["task","A","B"],[["x",0.5,0]]),0)

    def test_cli(self):
        def call(*args):
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                code=main([str(a) for a in args])
            return code,out.getvalue()
        table=ROOT/"examples"/"verified.csv"
        with TemporaryDirectory() as d:
            f=Path(d)/"totals.json"
            g=Path(d)/"answer.json"
            self.assertEqual(call("publish",table,"--budget",6,"-o",f)[0],0)
            self.assertEqual(call("review",f,"--gate")[0],4)
            self.assertEqual(call("answer",table,f,"-o",g)[0],0)
            self.assertEqual(call("review",g,"--gate")[0],3)
            self.assertTrue(json.loads(call("reconcile",table,g)[1])["matches"])
            self.assertTrue(json.loads(call("twins",f)[1])["synthetic"])
            self.assertIn("strict overtake",call("review",g,"--markdown")[1])
            for m in ("minimum","ordered"):
                self.assertEqual(json.loads(call("publish",table,"--budget",6,"--mode",m)[1]),
                                 json.loads(g.read_bytes()))
            self.assertEqual(call("review",ROOT/"review"/"multilingual.json","--gate")[0],3)


if __name__=="__main__":
    unittest.main()
