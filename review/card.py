"""Create a portable, recomputing HTML report from a public packet only."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from oneticket.table import decode
from oneticket.verdict import evaluate


def render(packet):
    evaluate(packet)
    template = (HERE/"One-Ticket-Review.html").read_text(encoding="utf8")
    marker = "const INITIAL_PACKET = null;"
    if template.count(marker)!=1:
        raise ValueError("unexpected HTML template")
    # Only the validated, closed-schema public packet reaches the JavaScript.
    # Parse a JSON string instead of inserting raw data as source code.
    literal = json.dumps(json.dumps(packet,ensure_ascii=True,separators=(",",":")))
    literal = literal.replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
    return template.replace(marker,"const INITIAL_PACKET = JSON.parse("+literal+");")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("packet", type=Path)
    cli.add_argument("output", type=Path)
    args=cli.parse_args()
    try:
        page = render(decode(args.packet.read_text(encoding="utf-8-sig")))
        with args.output.open("x",encoding="utf8",newline="\n") as f:
            f.write(page)
    except (OSError,ValueError,RecursionError) as e:
        cli.error(str(e))
