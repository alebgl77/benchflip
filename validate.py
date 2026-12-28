"""Offline reproduction entry point. Add --ui to test and rebuild the two browser pages."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

import repetition
import sweep
from benchflip.joint import identify, observed, release
from benchflip.table import read, require

ROOT = Path(__file__).resolve().parent
DATA = ROOT/"research"
PY = [sys.executable, "-B"]


def run(args, cwd=ROOT):
    subprocess.run(args, check=True, cwd=cwd)


def archived(name):
    return json.loads((DATA/name).read_bytes())


def main(ui):
    run([*PY, "examples/check_integration.py"])
    run([*PY,"-m","unittest","discover","-s","tests","-q"])
    run([*PY,"-m","unittest","discover","-s","classic","-q"])
    run([*PY,"-m","benchflip","verify","examples/verified.csv","research/audit.json"])
    t = read(ROOT/"examples"/"verified.csv")
    require(release(t)==archived("triples.json"), "triple release mismatch")
    require(release(t,["django__django"])==archived("plus-one.json"),"extra disclosure mismatch")
    require(identify(archived("plus-one.json"))["possible_counts"]==[3450],"disclosure failure")
    require(archived("switch.json")=={"sha256":t.digest,"observed":observed(t),
            "from_triples":identify(archived("triples.json"))},"switch mismatch")
    regenerated = subprocess.check_output([*PY,"research/disclosure_sweep.py"],cwd=ROOT)
    require(json.loads(regenerated)==archived("disclosure.json"),"disclosure sweep mismatch")
    for script in ("research/check_worlds.py","research/check_pairs.py",
                   "research/check_auxiliary.py","examples/verify_multiverse.py",
                   "research/verify_repetition.py"):
        run([*PY,script])
    require(repetition.run(archived("domain_counts.json"))==archived("repetition.json"),
            "repetition analysis mismatch")
    summary,rows = sweep.calculate()
    require(summary==archived("sweep.json"),"sweep summary mismatch")
    with (DATA/"quartets.csv").open(encoding="utf-8",newline="") as f:
        header,*body = list(csv.reader(f))
    require(len(header)==11 and [[str(v) for v in row] for row in rows]==body,
            "quartet sweep mismatch")
    if ui:
        for folder, script, html in (("ui","test.cjs","BenchFlip-Audit.html"),
                                     ("review","test.cjs","BenchFlip-Review.html"),
                                     ("classic","build.cjs","index.html")):
            path = ROOT/folder/html
            previous = path.read_bytes()
            run(["node",script],ROOT/folder)
            require(path.read_bytes()==previous,"page rebuild differs: "+html)
        run([*PY,"ui/crosscheck.py"])
        run([*PY,"review/crosscheck.py"])
        run([*PY,"review/test_card.py"])
    print("Reproduction complete. Browser engine tests", "included." if ui else "omitted.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--ui",action="store_true", help="requires Node.js, tested on 22")
    main(cli.parse_args().ui)
