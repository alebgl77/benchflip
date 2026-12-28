"""Run with python -m benchflip. Every operation is local and deterministic."""
import argparse
import csv
import json
import sys
from pathlib import Path

from . import __version__
from . import verdict
from .engine import audit
from .joint import identify, observed, release
from .table import decode, read, require


def parser():
    cli = argparse.ArgumentParser(prog="benchflip", description="Exact audits of benchmark selection")
    cli.add_argument("--version", action="version", version=__version__)
    parts = cli.add_subparsers(dest="op", required=True)
    for kind in ("lm", "inspect"):
        sub = parts.add_parser("ingest-" + kind, help="Check aligned logs and create a review packet")
        sub.add_argument("roster", type=Path, help="independent task,group CSV")
        sub.add_argument("--budget", type=int, required=True)
        sub.add_argument("--mode", choices=["totals", "ordered"], default="totals")
        sub.add_argument("-o", "--output", type=Path, help="create a new packet")
        if kind == "lm":
            sub.add_argument("--run", nargs=3, action="append", required=True,
                             metavar=("NAME", "SAMPLES_JSONL", "RESULTS_JSON"))
            sub.add_argument("--task", required=True)
            sub.add_argument("--metric", default="acc")
            sub.add_argument("--filter", default="none")
        else:
            sub.add_argument("--run", nargs=2, action="append", required=True,
                             metavar=("NAME", "LOG"))
            sub.add_argument("--scorer", required=True)
    for name, title in (
        ("publish", "Create a local benchflip/1 file. No network activity"),
        ("review", "Check an aggregate file without task results"),
        ("twins", "Construct opposite synthetic completions of undecided aggregates"),
        ("answer", "Add the next answer using the original table"),
        ("reconcile", "Check the file against the original private table"),
    ):
        sub = parts.add_parser(name, help=title, description=title)
        sub.add_argument("input", type=Path, help="packet JSON" if name in ("review","twins") else "score table")
        sub.add_argument("-o", "--output", type=Path, help="create a new file")
        if name == "publish":
            sub.add_argument("--budget", type=int, required=True)
            sub.add_argument("--mode", choices=["totals","ordered","minimum"], default="totals")
        if name == "review":
            sub.add_argument("--markdown", action="store_true")
            sub.add_argument("--gate", action="store_true", help="nonzero unless stable")
        if name in ("answer","reconcile"):
            sub.add_argument("packet", type=Path)
    for key, desc in (
        ("audit", "Audit a complete additive score table"),
        ("verify", "Recompute an audit and compare its entire JSON result"),
        ("switch", "Count observed matched-group four-way switches at the score bound"),
        ("release", "Build anonymized three-system histograms for the leading four systems"),
        ("identify", "Derive sharp bounds from a release without reading individual outcomes"),
    ):
        sub = parts.add_parser(key, help=desc, description=desc)
        sub.add_argument("input", type=Path, help="release JSON" if key=="identify" else "score table")
        if key == "verify":
            sub.add_argument("report", type=Path, help="JSON from the audit command")
        else:
            sub.add_argument("-o","--output", type=Path, help="create new JSON file instead of stdout")
        if key == "audit":
            sub.add_argument("--budget", type=int, default=1, help="total omissions allowed (default 1)")
            sub.add_argument("--cap", type=int, help="maximum omissions per group")
            sub.add_argument("--lower", action="store_true", help="lower scores win")
            sub.add_argument("--ties-fail", action="store_true", help="failure includes a tie for first")
            sub.add_argument("--locks", action="store_true", help="also compute minimum must-keep sets")
            sub.add_argument("--gate", action="store_true", help="exit 3 if unstable, tied or incomplete")
        if key == "release":
            sub.add_argument("--reveal", action="append", default=[], metavar="GROUP",
                             help="add its four-way success count (repeatable)")
    return cli


def _dump(obj):
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False)+"\n"


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    try:
        if args.op in ("ingest-lm", "ingest-inspect"):
            from .ingest import from_logs
            table = from_logs(args)
            publish = verdict.complete if args.mode == "ordered" else verdict.publish
            result = publish(table, args.budget)
        elif args.op in ("review","twins"):
            packet = decode(args.input.read_text(encoding="utf-8-sig"))
            result = verdict.twins(packet) if args.op=="twins" else verdict.evaluate(packet)
        elif args.op == "identify":
            result = identify(decode(args.input.read_text(encoding="utf-8-sig")))
        else:
            table = read(args.input)
            if args.op == "publish":
                if args.mode == "totals":
                    result = verdict.publish(table,args.budget)
                else:
                    result = verdict.complete(table,args.budget,hindsight=args.mode=="minimum")
            elif args.op in ("answer","reconcile"):
                packet = decode(args.packet.read_text(encoding="utf-8-sig"))
                operation = verdict.answer if args.op=="answer" else verdict.check_source
                result = operation(table,packet)
            elif args.op == "audit":
                result = audit(table, budget=args.budget, cap=args.cap, lower=args.lower,
                               ties_fail=args.ties_fail, locks=args.locks)
            elif args.op == "verify":
                supplied = decode(args.report.read_text(encoding="utf-8-sig"))
                require(isinstance(supplied,dict) and isinstance(supplied.get("parameters"),dict)
                        and set(supplied["parameters"])=={"budget","cap","lower","ties_fail","locks"},
                        "invalid audit report")
                expected = audit(table, **supplied["parameters"])
                require(_dump(supplied) == _dump(expected), "report mismatch")
                result = {"matches":True, "sha256":table.digest,
                          "status":expected["status"], "stable":expected["stable"]}
            elif args.op == "release":
                result = release(table, args.reveal)
            else:
                bounds = identify(release(table))
                result = {"observed":observed(table), "from_triples":bounds, "sha256":table.digest}
        text = verdict.markdown(packet) if getattr(args,"markdown",False) else _dump(result)
        if getattr(args, "output", None) is not None:
            with args.output.open("x", encoding="utf-8", newline="\n") as f:
                f.write(text)
        else:
            sys.stdout.write(text)
        if args.op == "review" and args.gate:
            return {"stable":0, "vulnerable":3, "undetermined":4}[result["status"]]
        if getattr(args, "gate", False) and (
            not result["stable"] or result.get("protection",{}).get("status","exact") != "exact"
        ):
            return 3
        return 0
    except (OSError, ValueError, csv.Error, RecursionError, TypeError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
