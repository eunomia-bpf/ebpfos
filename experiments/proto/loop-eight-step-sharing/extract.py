#!/usr/bin/env python3
"""Extract stock admission, loaded text, proof work and native/BPF checks."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def extract(out, csv_dir):
    report = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    raw = gzip.decompress((out / 'checks.txt.gz').read_bytes()).decode()
    admissions, checks, functions, rows, savings = [], [], [], [], []
    for line in raw.splitlines():
        if not (line.startswith('load ') or line.startswith('check ')): continue
        row = dict(part.split('=', 1) for part in line.split()[1:])
        for key in list(row):
            if key not in ['style', 'cohort', 'kind']: row[key] = int(row[key])
        if line.startswith('load '):
            admissions.append(row)
        else:
            assert row['sum'] == row['expected'] and row['observed'] == row['expected_observed'] and row['inputs_unchanged'] == 1
            checks.append(row)
    assert len(admissions) == 8 and all(row['rc'] == 0 for row in admissions)
    assert len(checks) == report['record']['correct_batches'] == 64
    for admission in admissions:
        name = admission['style']; callers = int(name[-1]); shared = name.startswith('shared')
        meta = report['jit'][name]; fn = meta['functions']
        # Inspect the loaded closure, rather than the combined ELF's unused code.
        assert {f['name'] for f in fn} == {name + '_entry', *[name + '_rec' + str(i) for i in range(callers)], *([name + '_group8'] if shared else [])}
        for i, f in enumerate(fn):
            end = fn[i+1]['bpf_offset'] if i+1 < len(fn) else meta['translated_slots']
            functions.append(dict(style=name, callers=callers, name=f['name'], translated_offset=f['bpf_offset'],
                                  translated_slots=end-f['bpf_offset'], jit_bytes=f['bytes']))
        stat = report['verification'][name]['statistics'][-1]
        matching = [r for r in checks if r['style'] == name]
        assert {(r['kind'], r['cohort']) for r in matching} == {(k, c) for k in ['bpf', 'native'] for c in ['zero', 'small', 'groups', 'mixed']}
        rows.append(dict(style=name, callers=callers, group_width=8, shared=int(shared), rc=admission['rc'], errno=admission['errno'],
                         bpf_matched_batches=4, native_matched_batches=4, iterations=matching[0]['iterations'],
                         functions=len(fn), translated_slots=meta['translated_slots'], jit_bytes=meta['jit_bytes'],
                         entry_jit_bytes=next(f['bytes'] for f in fn if f['name'] == name + '_entry'),
                         recurrence_jit_bytes=sum(f['bytes'] for f in fn if '_rec' in f['name']),
                         helper_jit_bytes=sum(f['bytes'] for f in fn if '_group8' in f['name']), **stat))
    for callers in [1, 2, 4, 8]:
        inline = next(r for r in rows if r['style'] == 'inline' + str(callers))
        shared = next(r for r in rows if r['style'] == 'shared' + str(callers))
        savings.append(dict(callers=callers, jit_bytes_saved=inline['jit_bytes']-shared['jit_bytes'],
                            translated_slots_saved=inline['translated_slots']-shared['translated_slots'],
                            processed_saved=inline['processed']-shared['processed'],
                            total_states_saved=inline['total_states']-shared['total_states'],
                            entry_jit_bytes_saved=inline['entry_jit_bytes']-shared['entry_jit_bytes']))
    result = dict(guest=report['guest_identity'], checked_batches=len(checks), sizes=rows, savings=savings)
    (out / 'audit.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode()))
    if csv_dir:
        for name, values in [('results.csv', rows), ('savings.csv', savings), ('checks.csv', checks), ('functions.csv', functions)]:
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
