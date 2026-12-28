"""Compare the public Python and JavaScript reviewers. No network or models."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from oneticket.table import decode, from_rows, read
from oneticket.verdict import answer, complete, evaluate, publish


# Pass only untrusted text and compare the complete verdict, including question order.
NODE = r"""
const {readFileSync} = require('node:fs');
const Verdict = require('./check.cjs');
const cases = JSON.parse(readFileSync(0, 'utf8'));
const results = cases.map(text => {
  let packet, verdict, initial;
  try {
    packet = Verdict.parse(text);
    initial = JSON.stringify(packet);
    verdict = Verdict.check(packet);
  } catch (err) {
    if (!(err instanceof Error)) throw err;
    return null;
  }
  if (JSON.stringify(packet) !== initial) throw Error('Reviewer changed its input');
  return verdict;
});
process.stdout.write(JSON.stringify(results));
"""


def real_packets():
    original = read(ROOT/"examples"/"verified.csv")
    initial = publish(original, 6)
    expected = {
        "before": initial,
        "after": answer(original, initial),
        "multilingual": None,
    }
    for stem, actual in expected.items():
        packet = decode((HERE/(stem+".json")).read_text(encoding="utf-8-sig"))
        if stem == "multilingual":
            actual = complete(read(ROOT/"examples"/"multilingual.csv"), packet["budget"])
        if packet != actual:
            raise ValueError(f"recorded {stem} packet differs from source")
        yield packet
    for budget in (0, 5, 7, 499):
        yield publish(original, budget)
    # A counterfactual path on the same margins, never attributed to the models.
    packet = deepcopy(initial)
    while (q := evaluate(packet)["question"]) is not None:
        packet["answers"].append(dict(q, yes=False))
        yield deepcopy(packet)
    if len(packet["answers"]) != 11 or evaluate(packet)["status"] != "stable":
        raise ValueError("wrong all-negative transcript")


def randomized_packets(count):
    rng = random.Random(20261228)
    produced = 0
    labels = ["éclair", "__proto__", "a|b", 'Name "4"', "M5", "M6"]
    while produced < count:
        n, size = rng.randint(3, 15), rng.randint(2, len(labels))
        groups = rng.randint(1, min(n, 5))
        rows = [[str(i), f"g{i % groups}", *(rng.randrange(2) for _ in range(size))]
                for i in range(n)]
        totals = list(map(sum, zip(*(r[2:] for r in rows))))
        if totals.count(max(totals)) != 1:
            continue
        table = from_rows(["task", "group", *rng.sample(labels, size)], rows)
        k = rng.randrange(n)
        p = publish(table, k)
        yield p
        # Test all intermediate answer states, generated against the original rows.
        if evaluate(p)["question"]:
            yield complete(table, k, hindsight=True)
            while evaluate(p)["question"]:
                p = answer(table, p)
                yield p
        produced += 1


def malformed():
    raw = (HERE/"after.json").read_text(encoding="utf-8-sig")
    p = decode(raw)
    a = p["answers"][0]
    for change in (
        {"format": "one-ticket/2"}, {"extra": True}, {"budget": True},
        {"budget": -1}, {"budget": 500}, {"systems": ["A", "A"]},
        {"groups": p["groups"] * 2}, {"groups": []}, {"answers": [a, a]},
        {"answers": [a, dict(a, yes=False)]}, {"answers": [dict(a, yes=1)]},
        {"answers": [dict(a, yes=None)]}, {"answers": [dict(a, group="?")]},
        {"answers": [dict(a, rival=p["systems"][0])]},
        {"answers": [dict(a, group="astropy__astropy")]},
        {"answers": [dict(a, witness=[])]},
    ):
        yield json.dumps(dict(p, **change))
    for name in ("", " bad", "bad\nname", "z"*161, p["systems"][1]):
        yield json.dumps(dict(p, systems=[name, *p["systems"][1:]]))
    for field, value in (("rows", 0), ("rows", 1000000000), ("rows", None),
                         ("passes", []), ("passes", [0]*10 + [23]),
                         ("passes", [True]*11)):
        yield json.dumps(dict(p, groups=[dict(p["groups"][0], **{field: value}),
                                         *p["groups"][1:]]))
    yield json.dumps(dict(p, groups=[dict(name="g", rows=500,
                                          passes=[1]*11)], answers=[]))
    # Each duplicate's final value alone would form a valid report.
    compact = json.dumps(p, separators=(",", ":"))
    for field, prefix in (("budget", '"budget":0,'), ("budget", r'"bud\u0067et":6,'),
                          ("yes", '"yes":false,'), ("rows", '"rows":0,')):
        key = json.dumps(field) + ":"
        yield compact.replace(key, prefix + key, 1)
    for number in ("6e0", "6.00000000000000001", "NaN"):
        yield compact.replace('"budget":6', '"budget":'+number, 1)
    yield raw[:-10]
    yield "[]"


def main():
    real = list(real_packets())
    random_cases = list(randomized_packets(200))
    bad = list(malformed())
    texts = [json.dumps(p) for p in real + random_cases] + bad
    expected = []
    for i, text in enumerate(texts):
        valid = i < len(real) + len(random_cases)
        try:
            result = evaluate(decode(text))
        except ValueError:
            if valid:
                raise
            result = None
        if not valid and result is not None:
            raise ValueError(f"Python accepted invalid example {i}")
        expected.append(result)
    raw = subprocess.check_output(["node", "-e", NODE], cwd=HERE,
                                  input=json.dumps(texts).encode("utf8"))
    actual = json.loads(raw)
    if len(actual) != len(expected):
        raise ValueError("missing reviewer results")
    for i, (a, b) in enumerate(zip(expected, actual)):
        if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True):
            raise ValueError(f"reviewer disagreement at index {i}: {a!r} != {b!r}")
    states = Counter(x["status"] for x in expected if x is not None)
    print(f"Public reviewer agreement on {len(real)} source and counterfactual packets, "
          f"{len(random_cases)} states from 200 random tables, {len(bad)} rejected inputs.")
    print("Valid states", dict(states))


if __name__ == "__main__":
    main()
