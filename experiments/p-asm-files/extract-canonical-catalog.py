#!/usr/bin/env python3
"""Recover compiler-consumed census fields from the committed data extracts."""
import argparse
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
MEMBER = 'p-asm-attribution-20261007/census-with-module.json'
FIELDS = {'function', 'size', 'address', 'closures_blocked',
          'ir_alias_source', 'module_asm_alias_target'}


def extract(paths):
    rows = {}; lengths = {}; total = None
    for path in paths:
        with Path(path).open() as stream:
            for record in csv.DictReader(stream):
                if record['member'] != MEMBER: continue
                key, value = record['key'], record['value']
                if key == 'functions.length':
                    total = int(value); continue
                match = re.fullmatch(r'functions\[(\d+)\]\.(.*)', key)
                if not match: continue
                index, field = int(match[1]), match[2]
                row = rows.setdefault(index, {})
                if field in FIELDS:
                    row[field] = int(value) if field in {'size', 'closures_blocked'} else value
                elif field == 'source_candidates.length':
                    lengths[index] = int(value); row.setdefault('source_candidates', [])
                else:
                    match = re.fullmatch(r'source_candidates\[(\d+)\]\.(nonrelocated_bytes_match|object|source)', field)
                    if not match: continue
                    candidate, field = int(match[1]), match[2]
                    candidates = row.setdefault('source_candidates', [])
                    while len(candidates) <= candidate: candidates.append({})
                    candidates[candidate][field] = ({'true': True, 'false': False}[value]
                                                    if field == 'nonrelocated_bytes_match' else value)
    if total is None or set(rows) != set(range(total)):
        raise ValueError('census extract does not contain every recorded function')
    for index, row in rows.items():
        if not {'function', 'closures_blocked', 'source_candidates'} <= row.keys():
            raise ValueError(f'missing required census fields at row {index}')
        if len(row['source_candidates']) != lengths[index] or any(
                set(candidate) != {'nonrelocated_bytes_match', 'object', 'source'}
                for candidate in row['source_candidates']):
            raise ValueError(f'incomplete source candidates at row {index}')
    # Unsized original entries stay unsized; no address or machine body is inferred.
    return [rows[index] for index in range(total)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('canonical-catalog.csv'))
    args = parser.parse_args()
    rows = extract(sorted((ROOT/'archive/history/data').glob('p-asm-attribution-20261007.tar.gz.*.csv')))
    with args.out.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['function', 'catalog_fields_json'])
        for record in rows:
            row = dict(record); name = row.pop('function')
            writer.writerow([name, json.dumps(row, sort_keys=True, separators=(',', ':'))])
    print(f'{len(rows)} functions; {sum(len(row["source_candidates"]) for row in rows)} candidates; {args.out.stat().st_size} bytes')


if __name__ == '__main__': main()
