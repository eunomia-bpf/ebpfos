#!/usr/bin/env python3
"""Extract selected assembly-body verdicts from a completed WK run; no builds."""
import argparse
import collections
import csv
import gzip
import json
from pathlib import Path


def extract(run, previous, output):
    with gzip.open(run / 'assembly-report.json.gz', 'rt') as stream:
        assembly = json.load(stream)
    with gzip.open(run / 'auxiliary-functions.jsonl.gz', 'rt') as stream:
        checked = {row['function']: row for row in map(json.loads, stream)}
    with previous.open(newline='') as stream:
        baseline = {row['function']: row for row in csv.DictReader(stream)
                    if row.get('kind', 'body') == 'body'}
    fields = ['function', 'assembly_status', 'closures_blocked', 'compiled',
              'instructions', 'own_body_verdict', 'previous_own_body_verdict',
              'detail', 'raw']
    totals = collections.Counter()
    admitted = set()
    with output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        for body in assembly['functions']:
            name = body['function']
            status = body['status']
            # An alias is a linking obligation, not another compiled body.
            row = checked.get(name, {}) if status == 'lifted' else {}
            verdict = row.get('own_body_verdict', status)
            totals[status] += 1
            if status == 'lifted':
                totals[verdict] += 1
                totals['compiled'] += bool(row.get('compiled'))
            if verdict == 'admitted':
                admitted.add(name)
            writer.writerow(dict(
                function=name, assembly_status=status,
                closures_blocked=body.get('closures_blocked', ''),
                compiled=row.get('compiled', ''),
                instructions=row.get('instructions', ''),
                own_body_verdict=verdict,
                previous_own_body_verdict=baseline.get(name, {}).get('own_body_verdict', 'absent'),
                detail=row.get('compiler_message') or row.get('verifier_message') or body.get('failure', ''),
                raw=str(run / ('auxiliary-functions.jsonl.gz' if row else 'assembly-report.json.gz'))))
    old_admitted = {name for name, row in baseline.items()
                    if row['own_body_verdict'] == 'admitted'}
    return dict(selected=len(assembly['functions']), counts=dict(totals),
                admission_gains=sorted(admitted - old_admitted),
                admission_losses=sorted(old_admitted - admitted))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--previous-csv', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(extract(args.run, args.previous_csv, args.out), sort_keys=True))
