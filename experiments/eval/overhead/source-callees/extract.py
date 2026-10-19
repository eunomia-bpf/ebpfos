#!/usr/bin/env python3
"""Extract finite original-callee admission attempts, without timing credit."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def extract(raw, out):
    out.mkdir(parents=True, exist_ok=True)
    def read(path):
        return json.loads(gzip.decompress((raw/path).read_bytes()))
    def table(name, rows):
        with (out/name).open('w') as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    outcomes = []
    for protocol in ['source', 'timespec', 'real-time', 'joined-source']:
        rows = read(Path(protocol)/'verified.json.gz')
        summary = read(Path(protocol)/'summary.json.gz')
        assert len(rows) == summary['selected']
        for row in rows:
            verdict = row.get('verdict', {})
            outcomes.append(dict(protocol=protocol, function=row['function'],
                compiled=int(row.get('ready', False)),
                admitted=int(verdict.get('admitted', False)),
                stage=verdict.get('stage', row.get('stage', '')),
                reason=verdict.get('verifier_message', row.get('diagnostic', ''))))
        assert sum(row.get('ready', False) for row in rows) == summary['compiled']
        assert sum(row.get('verdict', {}).get('admitted', False)
                   for row in rows) == summary['admitted']
    assert len(outcomes) == 8
    assert sum(row['compiled'] for row in outcomes) == 7
    assert sum(row['admitted'] for row in outcomes) == 2
    table('source-outcomes.csv', outcomes)
    joins = []
    for label in ['coarse', 'atime']:
        row = read(Path(label+'-join.json.gz'))
        assert row['rc'] == 0
        joins.append(dict(graph=label, rc=row['rc'], imports=row['stdout'].strip()))
    table('joins.csv', joins)
    print('8 graph attempts, 7 compilations, 2 admissions; 2 source joins replayed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    for name in ['raw', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    extract(args.raw, args.out)
