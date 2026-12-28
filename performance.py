"""Local timing check for the main audit only. Data generation and file I/O excluded."""
from statistics import median
from time import perf_counter_ns
from pathlib import Path
import random
import json
import platform
from oneticket.engine import audit
from oneticket.table import read, Table

ROOT=Path(__file__).resolve().parent


def simulate(n=10000,m=32):
    rng = random.Random(8800)
    tasks = tuple(f"t{i}" for i in range(n))
    groups = tuple(str(i%20) for i in range(n))
    names = tuple(f"m{i}" for i in range(m))
    columns = tuple(tuple(rng.randrange(10000) + (300 if j==0 else 0)
                          for _ in range(n)) for j in range(m))
    return Table(names,tasks,groups,columns,10000,"synthetic")


def time_audit(t, reps=7):
    baseline = audit(t,budget=6)
    if baseline["status"]!="exact":
        raise ValueError("tie, timing invalid")
    samples = []
    for _ in range(reps):
        start = perf_counter_ns()
        res = audit(t,budget=6)
        samples.append(perf_counter_ns()-start)
        if res!=baseline:
            raise ValueError("nondeterministic output")
    return dict(rows=len(t.tasks), systems=len(t.names), minimum=baseline["minimum"],
                ms_median=round(median(samples)/1e6,3),
                samples_ms=[round(x/1e6,3) for x in samples])


if __name__=="__main__":
    print(json.dumps(dict(python=platform.python_version(),system=platform.system(),
                     verified=time_audit(read(ROOT/"examples"/"verified.csv")),
                     synthetic=time_audit(simulate())),indent=2))
