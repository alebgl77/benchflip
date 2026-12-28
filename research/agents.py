"""Separate agent extension. See HAL-PLAN.md. Run from a BenchFlip checkout."""
from collections import defaultdict
import csv
from hashlib import sha1
import io
import json
from pathlib import Path
import sys
import argparse

from cohorts import HERE, compare, from_rows, require, cross_check

BLOB = "bf43b73c4810d211e844b9b792447eae6dfe6e5e"


def select(rows):
    by_run = defaultdict(list)
    tasks = set()
    for r in rows:
        tasks.add(r['task_id'])
        by_run[r['run_id']].append(r)
    accepted = []
    for key in sorted(by_run):
        entries = by_run[key]
        labels = {(r['agent_name'], r['model_name'], r['reasoning_effort']) for r in entries}
        if (len(labels) == 1 and len(entries) == len(tasks)
                and {r['task_id'] for r in entries} == tasks
                and all(r['score'] in ('0', '1') for r in entries)):
            accepted.append({r['task_id']: int(r['score']) for r in entries})
    return sorted(tasks), accepted, len(by_run) - len(accepted)


def run(directory, node=False):
    data = (directory / 'hal_response_matrix.csv').read_bytes()
    require(sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == BLOB,
            'Use the HAL file pinned in HAL-PLAN.md')
    sources = defaultdict(list)
    for row in csv.DictReader(io.StringIO(data.decode('utf-8'), newline='')):
        sources[row['benchmark']].append(row)
    require(len(sources) == 9, 'Incomplete HAL release')
    packets = [] if node else None
    results = {}
    for bench, rows in sorted(sources.items()):
        tasks, columns, excluded = select(rows)
        if len(columns) < 2:
            results[bench] = dict(status='insufficient runs', excluded=excluded)
            continue
        header = ['task', 'group'] + [f'r{i:03}' for i in range(len(columns))]
        for k in (10, 5, 20):
            table = from_rows(header, ([key, str(i % k), *(c[key] for c in columns)]
                                       for i, key in enumerate(tasks)))
            results[f'{bench}-{k}'] = dict(compare(table, packets), excluded=excluded)
        if node:
            cross_check(packets)
            print(f'{bench}: {len(packets)} packet evaluations matched.', file=sys.stderr)
            packets.clear()
    return results


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    cli.add_argument('--node', action='store_true')
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    report = run(args.directory, args.node)
    if args.check:
        require(report == json.loads((HERE / 'agents.json').read_bytes()), 'Report mismatch')
        print('All nine agent benchmarks and 18 sensitivity runs matched.')
    else:
        print(json.dumps(report, indent=2, sort_keys=True))
