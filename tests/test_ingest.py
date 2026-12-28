"""Two synthetic log formats, same six grades, same public packet."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from benchflip.verdict import evaluate

ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class LogRoundTrip(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.roster = self.folder / "roster.csv"
        self.roster.write_text("task,group\n0,x\n1,x\n2,y\n3,y\n4,z\n5,z\n", encoding="utf-8")
        self.runs = {"A": [1, 0, 1, 0, 1, 1], "B": [0, 0, 0, 1, 1, 1]}

    def write(self, name, value):
        path = self.folder / name
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
        return str(path)

    def inputs(self, kind, change=False):
        args = ["ingest-" + kind, str(self.roster), "--budget", "2"]
        args += ["--task", "demo"] if kind == "lm" else ["--scorer", "match"]
        for name, vec in self.runs.items():
            items = list(enumerate(vec))
            if name == "B":
                items.reverse()
            prefix = "private-input-" + ("new" if change and name == "B" else "")
            args.extend(["--run", name])
            if kind == "inspect":
                data = dict(version=2, status="success",
                            eval=dict(task="demo", dataset=dict(samples=6), config=dict(epochs=1)),
                            results=dict(total_samples=6, completed_samples=6, scores=[
                                dict(name="match", scorer="match", metrics={
                                    "accuracy": dict(name="accuracy", value=sum(vec)/6)})]),
                            samples=[dict(id=i, epoch=1, input=prefix+str(i), target="ok",
                                          scores=dict(match=dict(value=v))) for i, v in items])
                args.append(self.write(name+".json", data))
            else:
                rows = [dict(doc_id=i, doc_hash=digest(prefix+str(i)), prompt_hash=digest(name),
                             target_hash=digest("ok"), metrics=["acc"], filter="none", acc=v)
                        for i, v in items]
                hashes = "".join(r["doc_hash"]+r["prompt_hash"]+r["target_hash"] for r in rows)
                summary = {"configs": {"demo": {"task": "demo"}},
                           "higher_is_better": {"demo": {"acc": True}},
                           "versions": {"demo": 1}, "n-shot": {"demo": 0},
                           "n-samples": {"demo": {"original": 6, "effective": 6}},
                           "results": {"demo": {"acc,none": sum(vec)/6}},
                           "task_hashes": {"demo": digest(hashes)}}
                args.append(self.write(name+".jsonl", "".join(json.dumps(r)+"\n" for r in rows)))
                args.append(self.write(name+".json", summary))
        return args

    def invoke(self, *args, code=0):
        proc = subprocess.run([sys.executable, "-B", "-m", "benchflip", *args],
                              cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        self.assertNotIn("private-input-", proc.stdout + proc.stderr)
        return proc

    def test_equivalent_packets(self):
        for mode, status in (("totals", "undetermined"), ("ordered", "vulnerable")):
            outputs = [self.invoke(*self.inputs(k), "--mode", mode).stdout for k in ("lm", "inspect")]
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(evaluate(json.loads(outputs[0]))["status"], status)

    def test_changed_question_same_identifier(self):
        for kind in ("lm", "inspect"):
            result = self.invoke(*self.inputs(kind, change=True), code=2)
            self.assertIn("incompatible", result.stderr)

    def test_missing_from_every_run(self):
        with self.roster.open("a", encoding="utf-8") as f:
            f.write("6,z\n")
        for kind in ("lm", "inspect"):
            self.assertIn("roster", self.invoke(*self.inputs(kind), code=2).stderr)

    def test_never_overwrite_an_export(self):
        out = self.write("existing.json", "untouched")
        self.invoke(*self.inputs("inspect"), "-o", out, code=2)
        self.assertEqual(Path(out).read_text(), "untouched")
