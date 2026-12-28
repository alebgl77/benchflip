"""Exercise the public CLI and recount two synthetic six-task benchmarks."""
import csv
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, expected=0):
    run = subprocess.run([sys.executable, "-B", "-m", "benchflip", *args],
                         cwd=ROOT, capture_output=True, text=True)
    if run.returncode != expected:
        raise SystemExit(f"{args[0]} returned {run.returncode}, expected {expected}\n{run.stderr}")
    return run.stdout


def gate(packet, status, code):
    output = cli("review", packet, "--gate", expected=code)
    report = json.loads(output)
    if report != json.loads(cli("review", packet)):
        raise SystemExit("The gate changed the report")
    if report["status"] != status:
        raise SystemExit(f"Expected {status}, received {report['status']}")
    print(f"{packet.name}: {status} (exit {code})")
    return report


def recount(path):
    """Count strict overtakes by summing the rows left after each legal removal."""
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    cases = wins = ties = 0
    for size in range(3):
        for removed in combinations(range(len(rows)), size):
            if len({rows[i]["group"] for i in removed}) != size:
                continue
            kept = [row for i, row in enumerate(rows) if i not in removed]
            margin = sum(int(row["A"]) - int(row["B"]) for row in kept)
            cases += 1
            wins += margin < 0
            ties += margin == 0
    return cases, wins, ties


def main(folder):
    # A leads 4 to 3. Only the overlap of the two systems in group y changes.
    start = folder / "totals.json"
    for same, status, code, counts in [(1, "stable", 0, (19, 0, 5)),
                                       (0, "vulnerable", 3, (19, 1, 7))]:
        scores = folder / f"{status}.csv"
        scores.write_text(
            "task,group,A,B\n"
            "1,x,1,0\n2,x,0,0\n"
            f"3,y,1,{same}\n4,y,0,{1-same}\n"
            "5,z,1,1\n6,z,1,1\n", encoding="utf-8")
        observed = recount(scores)
        if observed != counts:
            raise SystemExit(f"Unexpected recount for {scores.name}: {observed}")
        totals = cli("publish", scores, "--budget", "2")
        if same:
            start.write_text(totals, encoding="utf-8")
            report = gate(start, "undetermined", 4)
            if report["question"] != {"group": "y", "rival": "B"}:
                raise SystemExit("Expected a question about B in group y")
        elif json.loads(totals) != json.loads(start.read_bytes()):
            raise SystemExit("The two tables should have identical group totals")
        result = folder / f"{status}.json"
        cli("answer", scores, start, "-o", result)
        report = gate(result, status, code)
        if report["status"] != ("vulnerable" if observed[1] else "stable"):
            raise SystemExit("The CLI disagrees with the recount")
        print(f"  Subsets {observed[0]} | Strict overtakes {observed[1]} | Ties {observed[2]}")
        cli("reconcile", scores, result)

    cli("reconcile", folder / "stable.csv", folder / "vulnerable.json", expected=2)
    print("Mismatched answer rejected (exit 2)")
    cli("review", folder / "stable.csv", "--gate", expected=2)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        main(Path(tmp))
