"""Byte-pinned comparison with the original leaderboards.json (optional)."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def verify(source):
    raw = source.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() != (
        "1609701d2d73b0f785d28d247155886062d942f1"
    ):
        raise ValueError("unexpected Git blob, check revision and line endings")
    boards = json.loads(raw)["leaderboards"]
    for name, date, version, size in (
            ("Verified","2026-02-17","2.0.0",500), ("Multilingual","2026-02-13","2.0.0a0",300)):
        board = next(b for b in boards if b["name"] == name)
        systems = [r for r in board["results"] if r.get("agent")=="mini-SWE-agent" and
                   r.get("mini-swe-agent_version")==version and r["date"]==date
                   and r.get("per_instance_details")]
        path = Path(__file__).with_name(name.lower()+".csv")
        with path.open(encoding="utf8",newline="") as f:
            header,*rows = list(csv.reader(f))
        ids = {r[0] for r in rows}
        if len(ids)!=size or len(rows)!=size or len(systems)!=11 or (
            header!=["task","group"]+[s["name"] for s in systems]
        ):
            raise ValueError("cohort mismatch")
        for i,s in enumerate(systems):
            if "System: Attempts - 1" not in s["tags"] or set(s["per_instance_details"])!=ids:
                raise ValueError("metadata mismatch")
            for task, group, *values in rows:
                if (task.rsplit("-",1)[0]!=group or len(values)!=11 or values[i] not in ("0","1")
                        or s["per_instance_details"][task]["resolved"] is not (values[i]=="1")):
                    raise ValueError((task,s["name"]))
        print(name, size*11,"cells checked")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("leaderboards",type=Path)
    verify(cli.parse_args().leaderboards)
