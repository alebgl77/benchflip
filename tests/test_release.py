"""End-to-end regression checks for inputs, reports, CLI gates, and reproducibility."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import combinations,product
import json
from pathlib import Path
from collections import Counter
import tempfile
import unittest

from benchflip.__main__ import main
from benchflip.engine import audit
from benchflip.joint import observed, identify, release
from benchflip.table import read, from_rows, decode

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT/"examples"


class Release(unittest.TestCase):
    def call(self, *args, code=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                result = main([str(a) for a in args])
            except SystemExit as exc:
                result = exc.code
        self.assertEqual(result, code, err.getvalue())
        return json.loads(out.getvalue()) if out.getvalue() else None

    def test_graded_source_and_caps(self):
        t = read(EX/"multiverse.csv")
        a = audit(t,budget=2,locks=True)
        self.assertEqual(a["leaders"], ["HC2"])
        self.assertEqual(a["minimum"], 2)
        self.assertEqual(a["protection"]["minimum"],2)
        self.assertEqual(a["protection"]["count"],2)
        self.assertEqual(a["protection"]["mandatory"],["UIPRMD-SASLR-C"])
        self.assertTrue(audit(t,budget=2,cap=1)["stable"])
        with self.assertRaises(ValueError):
            release(t)

    def test_locked_examples(self):
        for name, cap, size, count, mandatory in (
                ("verified", None,36,27029184,13),("verified",1,10,1,10),
                ("verified",2,24,260,6),("multilingual",1,19,1,19),
                ("multilingual",None,26,378,0)):
            t = read(EX/(name+".csv"))
            a = audit(t,budget=6,cap=cap,locks=True)
            p = a["protection"]
            self.assertEqual((p["minimum"],p["count"],len(p["mandatory"])),
                             (size,count,mandatory))
            self.assertTrue(set(p["mandatory"]) <= set(p["example"]) <= set(p["possible"]))

    def test_exact_counter_and_reveal(self):
        path = EX/"verified.csv"
        summary = self.call("switch",path)
        self.assertEqual(summary["from_triples"]["possible_counts"], [0,3450,39744])
        self.assertEqual(summary["observed"]["constructions"],3450)
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)/"anon.json"
            self.call("release",path,"--reveal","django__django","-o",dest)
            self.assertNotIn("django__django-12406", dest.read_text())
            self.assertEqual(self.call("identify",dest)["possible_counts"],[3450])
            self.call("release",path,"--reveal","unknown",code=2)
            self.call("release",path,"-o",dest,code=2)
        r = self.call("switch", EX/"multilingual.csv")
        self.assertEqual(r["from_triples"]["possible_counts"],[0])
        self.assertIsNone(r["observed"]["example"])

    def test_cli_digest_gate_and_tampering(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"t.csv"
            p.write_text("task,A,B\nr,1,0\ns,0,1\nt,1,0\n")
            dest = Path(folder)/"result.json"
            self.call("audit",p,"--budget",2,"--gate","--locks","-o",dest,code=3)
            self.assertTrue(self.call("verify",p,dest)["matches"])
            self.assertTrue(self.call("audit",p,"--gate")["stable"])
            self.call("audit",p,"--ties-fail","--gate",code=3)
            self.call("audit",p,"--budget",3,code=2)
            before = dest.read_text()
            dest.write_text(before.replace('"stable": false','"stable": 0'))
            self.call("verify",p,dest,code=2)
            dest.write_text(before)
            p.write_text("task,A,B\nr,0,1\ns,1,0\nt,1,0\n")
            self.call("verify",p,dest,code=2)
            p.write_text("task,A,B\nr,0,1\ns,1,0\n")
            self.assertEqual(self.call("audit",p,"--gate",code=3)["status"],"baseline_tie")

    def test_read_four_formats(self):
        payloads = {"csv":'\ufefftask,group,A,B\r\n"a,x",y,0.01,2e-3\r\nb,z,3,4\r\n',
                    "tsv":"task\tgroup\tA\tB\na,x\ty\t0.01\t2e-3\nb\tz\t3\t4"}
        entries = ['{"task":"a,x","group":"y","A":0.01,"B":2e-3}',
                   '{"group":"z","task":"b","B":4,"A":3}']
        payloads["json"] = "["+",".join(entries)+"]"
        payloads["jsonl"] = "\n".join(entries)
        with tempfile.TemporaryDirectory() as folder:
            for ext,data in payloads.items():
                path = Path(folder)/("test."+ext)
                path.write_bytes(data.encode("utf8"))
                t = read(path)
                self.assertEqual(t.tasks, ("a,x","b"))
                self.assertEqual(t.columns, ((10,3000),(2,4000)))
                self.assertEqual(audit(t,lower=True)["leaders"],["A"])
        with self.assertRaises(ValueError):
            decode('{"a":1,"a":2}')

    def test_proper_marginals_cannot_decide_any_q(self):
        for q in range(4,10):
            # Every (q-1)-system subtable agrees, including full scores.
            extra = [(1,1,0)+(0,)*(q-3),(1,0,1)+(0,)*(q-3)]
            worlds = [[s for s in product((0,1),repeat=q) if sum(s)%2==r]+extra
                      for r in (0,1)]
            for i in range(q):
                counts = [Counter(s[:i]+s[i+1:] for s in w) for w in worlds]
                self.assertEqual(*counts)
            self.assertFalse(any(sum(s)==1 for s in worlds[0]))
            core = [s for s in worlds[1][:-2] if sum(s)!=1]
            self.assertEqual(len(core),len(worlds[1])-q-2)
            self.assertEqual(len(set(map(sum,zip(*core)))),1)
            for i in range(q):
                pivot = tuple(int(i==j) for j in range(q))
                self.assertIn(pivot,worlds[1])
                totals = list(map(sum,zip(*core,pivot)))
                self.assertEqual(totals.index(max(totals)),i)
                self.assertEqual(totals.count(max(totals)),1)

    def test_isolated_exponent_and_tie_boundary(self):
        with self.assertRaises(ValueError):
            decode("1e99999999999999999999999999")
        t=from_rows(["task","a","b","c","d","e"], [["0",1,1,1,1,1]])
        with self.assertRaisesRegex(ValueError,"tie"):
            release(t)


if __name__=="__main__":
    unittest.main()
