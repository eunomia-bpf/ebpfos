#!/usr/bin/env python3
"""Extract admission, proof work, public loaded code and complete fixture checks."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path


def extract(out, csv_dir):
    report = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    raw = gzip.decompress((out / 'checks.txt.gz').read_bytes()).decode()
    admissions, checks, inputs, functions, rows = [], [], [], [], []
    for line in raw.splitlines():
        if not line.startswith(('load ', 'check ', 'input ')): continue
        row = dict(part.split('=', 1) for part in line.split()[1:])
        for key in list(row):
            if key not in ['style', 'cohort', 'kind', 'distribution']: row[key] = int(row[key])
        if line.startswith('load '): admissions.append(row)
        elif line.startswith('input '): inputs.append(row)
        else:
            assert row['sum'] == row['expected'] and row['observed'] == row['expected_observed'] and row['inputs_unchanged'] == 1
            checks.append(row)
    assert len(admissions) == 6 and all(row['rc'] == 0 for row in admissions)
    assert len(checks) == report['record']['correct_batches'] == 144
    assert len(inputs) == 4 * 3 * 256
    for admission in admissions:
        name = admission['style']; dispatch, style = name.split('_'); shared = style == 'shared'
        meta = report['jit'][name]; fn = meta['functions']
        assert {f['name'] for f in fn} == {name + '_entry', *[style + '_rec' + str(i) for i in range(8)], *(['shared_group8'] if shared else [])}
        for i, f in enumerate(fn):
            end = fn[i+1]['bpf_offset'] if i+1 < len(fn) else meta['translated_slots']
            functions.append(dict(entry=name, name=f['name'], translated_offset=f['bpf_offset'],
                translated_slots=end-f['bpf_offset'], jit_bytes=f['bytes'], address=f['address']))
        stat = report['verification'][name]['statistics'][-1]
        matching = [r for r in checks if r['style'] == name]
        assert {(r['kind'], r['cohort'], r['distribution']) for r in matching} == {
            (k,c,d) for k in ['bpf','native'] for c in ['zero','small','groups','mixed'] for d in ['uniform','hot0','hot7']}
        rows.append(dict(entry=name, dispatch=dispatch, style=style, rc=admission['rc'], errno=admission['errno'],
            bpf_matched_batches=12, native_matched_batches=12, iterations=256, functions=len(fn),
            translated_slots=meta['translated_slots'], jit_bytes=meta['jit_bytes'],
            entry_jit_bytes=next(f['bytes'] for f in fn if f['name'] == name + '_entry'),
            recurrence_jit_bytes=sum(f['bytes'] for f in fn if '_rec' in f['name']),
            helper_jit_bytes=sum(f['bytes'] for f in fn if '_group8' in f['name']), **stat))
    stack_raw = gzip.decompress((out / 'bpf-stack-sizes.gz').read_bytes()).decode()
    stacks = [dict(name=name, stack_bytes=int(size, 16)) for name,size in re.findall(
        r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-fA-F]+)', stack_raw)]
    assert len(stacks) == 23
    execution = [dict(kvm_runs=1, stock_admissions=6, bpf_matched_batches=72, native_matched_batches=72,
                      guest=report['guest_identity'][0], timing=False)]
    result = dict(guest=report['guest_identity'], checked_batches=len(checks), sizes=rows)
    (out / 'audit.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode()))
    if csv_dir:
        for name, values in [('results.csv',rows),('checks.csv',checks),('inputs.csv',inputs),('functions.csv',functions),
                             ('ir.csv',report['ir']),('frontend.csv',report['frontend']),('code.csv',report['code']),
                             ('stack.csv',stacks),('execution.csv',execution)]:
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
