"""Reproduce the two strata in PLAN-10.md. The input directory stays local."""
import argparse
from collections import Counter
import csv
from hashlib import sha1
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from benchflip.table import Table, from_rows, read, require
from benchflip.verdict import complete, evaluate
from examples.workbench_check import load

# Git blob IDs at google-deepmind/proeval 2b8fbcfb1a8262c1acccb10fa1f2d4707a2d2296
BLOBS = {
    'gsm8k': 'b7e460b15d207daf525161be0b5f24ab346598fb',
    'svamp': '4e6000e8bcee10d40b7642b16c954fee4b00302c',
    'mmlu': '74c69df2c4e3fdc8f282f78613a4f0cda2a13ca6',
    'strategyqa': 'e56809a7c4ff6ddd1065b0fd63ad15052e9ccde6',
    'gqa': '0045a84af5992fa121b0185d033ae905f5ea859c',
    'jigsaw': '78f68d1c0afdb31263715204e5f8d0ade5d2012d',
}


def proeval(folder, name):
    import io
    raw = (folder / (name + '_predictions.csv')).read_bytes()
    require(sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            == BLOBS[name], 'Unexpected ProEval file for ' + name)
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8'), newline=''), strict=True)
    labels = sorted(k for k in reader.fieldnames if k.startswith('label_'))
    codes = {'1.0': 0, '0.0': 1}  # ProEval labels failures as 1.
    rows = [[r['index'], str(int(r['index']) % 10), *(codes[r[k]] for k in labels)]
            for r in reader]
    require(sorted(int(r[0]) for r in rows) == list(range(len(rows))), 'Invalid roster')
    return from_rows(['task', 'group', *(k[6:] for k in labels)], rows)


def development(folder):
    for track in ('verified', 'multilingual'):
        yield track, read(ROOT / 'examples' / (track + '.csv'))
    roster, grades = load(folder / 'item_level_results.csv.gz')
    names = sorted({m for _, m in grades})
    templates = {key: f't{i:02}' for i, key in enumerate(sorted(set(roster.values())))}
    yield 'workbench', from_rows(
        ['task', 'group', *names],
        ([t, templates[roster[t]], *(grades[t, m] for m in names)] for t in sorted(roster)))
    source = json.loads((HERE / 'domain_counts.json').read_bytes())
    for trial in range(10):
        rows = []
        for domain, cells in source['runs'][str(trial)].items():
            for pattern, count in enumerate(cells):
                for _ in range(count):
                    rows.append([str(len(rows)), domain, *f'{pattern:04b}'])
        yield f'mmlu-pro-{trial}', from_rows(['task', 'group', *source['source']['counts']], rows)


def compact(packet):
    return json.dumps(packet, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def review(table, budget, packets):
    packet = complete(table, budget)
    before = dict(packet, answers=[])
    initial, final = evaluate(before), evaluate(packet)
    require(final['status'] != 'undetermined', 'Incomplete review')
    for item in (before, packet):
        if packets is not None:
            packets.append([item, evaluate(item)])
    return dict(open=int(initial['status'] == 'undetermined'),
                flips=int(final['status'] == 'vulnerable'), answers=len(packet['answers']),
                start_bytes=len(compact(before)), end_bytes=len(compact(packet)))


def compare(t, packets=None):
    """Use a separate row-level counting argument to check both packet verdicts."""
    require(t.binary and t.scale == 1 and len(t.tasks) > 2, 'Need three or more binary rows')
    order = sorted(range(len(t.tasks)), key=lambda i: t.groups[i])
    groups = tuple(t.groups[i] for i in order)
    tasks = tuple(t.tasks[i] for i in order)
    models = sorted(zip(t.names, t.columns))
    names = tuple(n for n, _ in models)
    cols = tuple(tuple(col[i] for i in order) for _, col in models)
    points = tuple(map(sum, cols))
    best = max(points)
    top = points.index(best) if points.count(best) == 1 else None
    size = len(set(groups))
    out = dict(n=len(tasks), systems=len(names), groups=size)
    totals = Counter(ties=0, eligible=0, one=0, unrestricted=0, witnesses=0,
                     threshold_possible=0, resolved_by_counts=0)
    minima = []
    for i, j in combinations(range(len(names)), 2):
        if points[i] == points[j]:
            totals['ties'] += 1
            continue
        lead, other = (i, j) if points[i] > points[j] else (j, i)
        gap = points[lead] - points[other]
        wins = Counter(g for g, a, b in zip(groups, cols[lead], cols[other]) if a > b)
        count = sum(wins.values())
        # Distinct-group pairs of leader-only wins, counted once per unordered pair.
        ways = (count * count - sum(v * v for v in wins.values())) // 2 if gap == 1 else 0
        possible = len(wins) > gap and gap + 1 < len(tasks)
        if top == lead and possible:
            minima.append(gap + 1)
        totals.update(eligible=1, one=int(gap == 1), witnesses=ways,
                      unrestricted=int(gap == 1 and count >= 2),
                      threshold_possible=int(gap < size and gap + 1 < len(tasks)))
        pair = Table((names[i], names[j]), tasks, groups, (cols[i], cols[j]), 1, '')
        for prefix, budget, expected in (('two', 2, ways > 0),
                                         ('threshold', min(gap + 1, len(tasks) - 1), possible)):
            result = review(pair, budget, packets)
            require(result['flips'] == expected, f'Pair mismatch {names[i]}, {names[j]}')
            totals.update({prefix + '_' + k: v for k, v in result.items()})
            if prefix == 'two' and gap == 1:
                totals['resolved_by_counts'] += 1 - result['open']
    if top is None:
        out.update(leader=None, status='tied')
    else:
        all_models = Table(names, tasks, groups, cols, 1, '')
        result = review(all_models, 2, packets)
        minimum = min(minima, default=None)
        require(result['flips'] == (minimum == 2), 'First-place mismatch')
        out.update(leader=names[top], gap=best - sorted(points)[-2], minimum=minimum,
                   status='vulnerable' if result['flips'] else 'stable', top_review=result)
    return dict(out, **totals)


def cross_check(packets):
    program = """
const fs = require('node:fs'), assert = require('node:assert/strict')
const verifier = require('./review/check.cjs')
for (const [packet, result] of JSON.parse(fs.readFileSync(0,'utf8'))) {
  assert.deepStrictEqual(verifier.check(packet), result)
}
"""
    subprocess.run(['node', '-e', program], cwd=ROOT, input=compact(packets), check=True)


def run(folder, node=False):
    packets = [] if node else None
    results = {}
    for name in BLOBS:
        t = proeval(folder, name)
        for k in (10, 5, 20):
            groups = tuple(str(int(key) % k) for key in t.tasks)
            results[f'{name}-{k}'] = compare(
                Table(t.names, t.tasks, groups, t.columns, 1, ''), packets)
    for name, table in development(folder):
        results[name] = compare(table, packets)
    if node:
        cross_check(packets)
        print(f'{len(packets)} packet evaluations matched in Node.', file=sys.stderr)
    return results


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    cli.add_argument('--node', action='store_true')
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    report = run(args.directory, args.node)
    if args.check:
        require(report == json.loads((HERE / 'cohorts.json').read_bytes()), 'Report mismatch')
        print('All ten cohorts and 21 sensitivity runs matched.')
    else:
        print(json.dumps(report, indent=2, sort_keys=True))
