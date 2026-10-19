#!/usr/bin/env python3
"""Collect recorded stops for names without a body comparison; no compilation."""
import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return list(csv.DictReader(path.read_text().splitlines()))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--root', type=Path, default=HERE)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    missing = {r['function']: r for r in read(args.root/'scale-current-coverage.csv')
               if r['input_matched'] == '0'}
    values = []
    for table in sorted(args.root.glob('scale-*/scale-input-stops.csv')):
        for row in read(table):
            name = row['function']
            if name in missing:
                values.append(dict(coverage_status=missing[name]['status'],
                    protocol=table.parent.name, **row))
    # Later source refreshes can reveal an earlier dependency or layout stop;
    # retain these beside the original protocol, rather than replacing history.
    for study in ['nofault', 'identities', 'file-core', 'vma-serial', 'file-ref', 'catalog']:
        for row in read(args.root/('scale-'+study)/'source-outcomes.csv'):
            name = row['function']
            if name in missing:
                values.append(dict(coverage_status=missing[name]['status'],
                    protocol='scale-'+study+'-configured-source', function=name,
                    preparation_status=row.get('entry_status',row.get('prepared')),
                    preparation_stage=row['stage'], preparation_reason=row['reason'],
                    load_errnos='', cold_errnos='', observer_errnos=''))
    for study in ['opaque-source-records', 'source-callees']:
        for row in read(args.root/study/'source-outcomes.csv'):
            name = row['function']
            if name in missing:
                values.append(dict(coverage_status=missing[name]['status'],
                    protocol=study+'-'+row['protocol'], function=name,
                    preparation_status='compiled' if row['compiled']=='1' else 'native',
                    preparation_stage=row['stage'], preparation_reason=row['reason'],
                    load_errnos='', cold_errnos='', observer_errnos=''))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('w') as stream:
        writer = csv.DictWriter(stream, list(values[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(values)
    print(f'{len(missing)} names without body prices; {len(values)} recorded protocol/source rows; no new execution')


if __name__ == '__main__':
    main()
