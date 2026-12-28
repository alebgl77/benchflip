"""Compare Python and JavaScript thresholds, every opponent and witness."""
import json
import subprocess
import sys
from pathlib import Path

UI = Path(__file__).resolve().parent
PROJECT = UI.parent if (UI.parent / "benchflip").is_dir() else UI.parent / "ot"
sys.path.insert(0, str(PROJECT))
from benchflip import engine, table

NODE = r"""
const fs = require('node:fs');
const {parse,audit} = require('./engine.cjs');
const output = [];
for(const path of process.argv.slice(1)){
  const data = parse(fs.readFileSync(path,'utf8'));
  for(const direction of ['max','min'])for(const cap of [null,0,1,2,7]){
    const res = audit(data,direction,cap);
    output.push({
      scale:String(data.scale),totals:data.totals.map(String),
      leaders:res.leaders.map(i=>data.names[i]), minimum:res.minimum,
      opponents:Object.fromEntries(res.comparisons.map(c=>[data.names[c.i],{
        gap:String(c.gap), minimum:c.minimum,
        witness:c.minimum===null?null:c.removed.map(i=>data.rows[i].id)
      }]))
    });
  }
}
process.stdout.write(JSON.stringify(output));
"""


def check():
    paths = sorted((PROJECT / "examples").glob("*.csv"))
    if not paths:
        raise ValueError("No examples found")
    raw = subprocess.check_output(["node", "-e", NODE, *map(str, paths)], cwd=UI)
    results = iter(json.loads(raw))
    runs = comparisons = 0
    for path in paths:
        data = table.read(path)
        for lower in (False, True):
            for cap in (None, 0, 1, 2, 7):
                out = engine.audit(data, budget=0, cap=cap, lower=lower)
                expected = {
                    "scale": str(data.scale),
                    "totals": [str(sum(col)) for col in data.columns],
                    "leaders": out["leaders"],
                    "minimum": out["minimum"],
                    "opponents": {
                        name: dict(gap=str(p["gap"]), minimum=p["minimum"], witness=p["witness"])
                        for name, p in out.get("opponents", {}).items()
                    },
                }
                if next(results) != expected:
                    raise ValueError((path.name, lower, cap))
                runs += 1
                comparisons += len(expected["opponents"])
    if next(results, None) is not None:
        raise ValueError("Unexpected additional JS results")
    print(f"CLI and browser agree on {runs} runs and {comparisons} opponent results.")


if __name__ == "__main__":
    check()
