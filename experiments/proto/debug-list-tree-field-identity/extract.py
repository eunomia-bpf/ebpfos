#!/usr/bin/env python3
"""Extract small data from the focused compiler diagnostic, without IR logic."""
import argparse
import collections
import csv
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEST = HERE


def write(name, fields, rows):
    with (DEST / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    global DEST
    p = argparse.ArgumentParser()
    p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--dest', type=Path, default=HERE)
    args = p.parse_args()
    DEST = args.dest
    DEST.mkdir(parents=True, exist_ok=True)
    data = {}
    for name in ['sites', 'claims']:
        with gzip.open(args.raw / (name + '.tsv.gz'), 'rt') as f:
            reader = csv.DictReader(f, delimiter='\t')
            fields = reader.fieldnames
            data[name] = list(reader)
        write(name + '.csv', fields, data[name])
    counts = collections.Counter()
    for r in data['sites']:
        relation = 'unresolved'
        if r['verdict'] in ['recovered_candidate', 'outside_target_candidate']:
            relation = 'same_field' if (r['old_type'], r['old_field']) == (
                r['recovered_type'], r['recovered_field']) else 'different_field'
        counts[r['function'], r['old_binding'], r['verdict'], relation] += 1
    write('coverage.csv', ['function', 'old_binding', 'verdict', 'relation', 'stores'], [
        dict(zip(['function', 'old_binding', 'verdict', 'relation', 'stores'], (*k, n)))
        for k, n in sorted(counts.items())])
    records = []
    for name in ['first/build', 'first/analyze', 'third/build', 'third/analyze',
                 'build', 'analyze', 'inspect-build', 'inspect']:
        if not (args.raw / (name + '.gz')).exists():
            continue
        with gzip.open(args.raw / (name + '.gz'), 'rt') as f:
            r = json.loads(next(f))
        records.append(dict(step=name, seconds=r['seconds'], rc=r['rc'],
                            cumulative_child_peak_kib=r['child_peak_kib'],
                            evidence=name + '.gz', scope='host_diagnostic'))
    write('host.csv', list(records[0]), records)
    attempts = []
    for label in ['first', 'second', 'third']:
        if not (args.raw / label / 'sites.tsv.gz').exists():
            continue
        with gzip.open(args.raw / label / 'sites.tsv.gz', 'rt') as f:
            reader = csv.DictReader(f, delimiter='\t')
            fields = reader.fieldnames
            raw_rows = list(reader)
            partial = [r for r in raw_rows if None not in r and None not in r.values()]
        write(label + '-partial.csv', fields, partial)
        attempts.append(dict(attempt=label, outcome='exit_unknown' if label == 'second' else 'stopped',
                             rc='' if label == 'second' else '-15', complete_rows=len(partial),
                             incomplete_rows=len(raw_rows)-len(partial), planned_stores=208,
                             evidence=label+'/sites.tsv.gz'))
    attempts.append(dict(attempt='final', outcome='complete', rc=0, complete_rows=len(data['sites']),
                         incomplete_rows=0, planned_stores=208, evidence='analyze.gz'))
    write('attempts.csv', list(attempts[0]), attempts)
    total = sum(f.stat().st_size for f in DEST.glob('*.csv'))
    print('Key CSV bytes:', total)
    if total > 1_000_000:
        raise RuntimeError('extract exceeds 1 MB')


if __name__ == '__main__':
    main()
