#!/usr/bin/env python3
"""Compare retained entry preparations before/after the existing NULL pass."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path


def json_file(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def loads(folder):
    with gzip.open(folder / 'kvm/compiled/functions.csv.gz', 'rt') as f:
        return {r['function']: r for r in csv.DictReader(f)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['before', 'after', 'out']:
        p.add_argument('--' + key, type=Path, required=True)
    a = p.parse_args()
    before, after = loads(a.before), loads(a.after)
    ids = {r['function']: r['id'] for r in json_file(a.after / 'source-members.json.gz')}
    rows = []
    for row in json_file(a.after / 'prepared/functions.json.gz'):
        name, index = row['function'], ids[row['function']]
        directory = Path('prepared') / str(index) / 'component'
        data = gzip.decompress((a.after / directory / 'null-uses-0.log.gz').read_bytes()).decode()
        report = json.loads(data.strip().splitlines()[-1])
        old_fields = gzip.decompress((a.before / directory / 'fields.tsv.gz').read_bytes())
        new_fields = gzip.decompress((a.after / directory / 'fields.tsv.gz').read_bytes())
        assert old_fields == new_fields
        rows.append(dict(function=name, inserted_checks=report['checked_null_uses'],
            old_load=before[name]['load_first'], new_load=after.get(name, before[name])['load_first'],
            newly_linked=before[name]['load_first'] != '0' and after.get(name, {})['load_first'] == '0',
            owner_table_equal=True))
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / 'checks.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(functions=len(rows), inserted_checks=sum(r['inserted_checks'] for r in rows),
                          newly_linked=sum(r['newly_linked'] for r in rows), owner_tables_equal=True)))


if __name__ == '__main__':
    main()
