#!/usr/bin/env python3
"""Report loaded helper addresses, per-program text and checked outputs."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def extract(out, csv_dir):
    report = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    raw = gzip.decompress((out / 'checks.txt.gz').read_bytes()).decode()
    symbols = gzip.decompress((out / 'bpf-symbols.gz').read_bytes()).decode()
    elf_helpers = sum(line.split()[-1:] == ['common_group16'] for line in symbols.splitlines())
    checks, aggregates, programs, functions = [], [], [], []
    for line in raw.splitlines():
        if not any(line.startswith(prefix) for prefix in ['load ', 'map ', 'check ', 'aggregate ']): continue
        row = dict(part.split('=', 1) for part in line.split()[1:])
        for key in list(row):
            if key not in ['style', 'cohort', 'kind']: row[key] = int(row[key])
        if line.startswith('load '): admission = row
        elif line.startswith('map '): map_info = row
        elif line.startswith('check '):
            assert row['sum'] == row['expected'] and row['observed'] == row['expected_observed'] and row['inputs_unchanged'] == 1
            checks.append(row)
        else:
            assert row['sum'] == row['combined'] and row['final'] == row['combined_final']
            aggregates.append(row)
    assert admission['object_rc'] == 0
    assert len(checks) == report['record']['correct_batches'] == 72 and len(aggregates) == 8
    for name, meta in report['jit'].items():
        fn = meta['functions']; helper = next(f for f in fn if f['name'] == 'common_group16')
        recurrences = [f for f in fn if f['name'].startswith('common_rec')]
        assert len(recurrences) == (8 if name == 'combined' else 1)
        for i, f in enumerate(fn):
            end = fn[i+1]['bpf_offset'] if i+1 < len(fn) else meta['translated_slots']
            functions.append(dict(program=name, program_id=meta['program_id'], name=f['name'],
                                  address=f['address'], translated_slots=end-f['bpf_offset'], jit_bytes=f['bytes']))
        stat = report['verification'][name]['statistics'][-1]
        programs.append(dict(program=name, object_rc=admission['object_rc'], errno=admission['errno'],
                             program_id=meta['program_id'], data_map_id=map_info['id'],
                             functions=len(fn), translated_slots=meta['translated_slots'], jit_bytes=meta['jit_bytes'],
                             entry_jit_bytes=next(f['bytes'] for f in fn if f['name'] == name + '_entry'),
                             recurrence_jit_bytes=sum(f['bytes'] for f in recurrences),
                             helper_address=helper['address'], helper_jit_bytes=helper['bytes'],
                             helper_bytes_equal=int(report['same_helper_bytes']), bpf_checked_batches=4, native_checked_batches=4, **stat))
    combined = next(r for r in programs if r['program'] == 'combined')
    separate = [r for r in programs if r['program'] != 'combined']
    regions = sorted((r['helper_address'], r['helper_address']+r['helper_jit_bytes']) for r in programs)
    helper_regions_disjoint = all(a[1] <= b[0] for a, b in zip(regions, regions[1:]))
    totals = []
    for role, rows in [('combined', [combined]), ('separate', separate), ('all_loaded', programs)]:
        totals.append(dict(role=role, elf_helper_definitions=elf_helpers, loaded_programs=len(rows), unique_helper_addresses=len({r['helper_address'] for r in rows}),
                           helper_regions_disjoint=int(helper_regions_disjoint), helper_bytes_equal=int(report['same_helper_bytes']),
                           unique_data_maps=len({r['data_map_id'] for r in rows}),
                           **{key: sum(r[key] for r in rows) for key in ['translated_slots', 'jit_bytes', 'entry_jit_bytes', 'recurrence_jit_bytes', 'helper_jit_bytes', 'processed', 'total_states']}))
    result = dict(guest=report['guest_identity'], checked_batches=len(checks), programs=programs, totals=totals)
    (out / 'audit.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode()))
    if csv_dir:
        for name, values in [('results.csv', programs), ('totals.csv', totals), ('checks.csv', checks), ('aggregates.csv', aggregates), ('functions.csv', functions)]:
            with (csv_dir / name).open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=list(values[0]), lineterminator='\n')
                writer.writeheader(); writer.writerows(values)
            assert (csv_dir / name).stat().st_size <= 1000000
            print(name, len(values), 'rows', (csv_dir / name).stat().st_size, 'bytes')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    extract(args.out, args.csv_dir)
