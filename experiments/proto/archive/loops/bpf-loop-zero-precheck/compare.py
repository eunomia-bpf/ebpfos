#!/usr/bin/env python3
"""Compare saved compiler output/counters with the published implicit-zero fixture."""
import argparse
import csv
import gzip
import json
from pathlib import Path
from run import entry_text


def compare(out, prior, csv_dir):
    now = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    old = json.loads(gzip.decompress((prior / 'results.json.gz').read_bytes()))
    texts = [gzip.decompress((p / 'checks.txt.gz').read_bytes()).decode().splitlines()
             for p in [prior, out]]
    same = {}
    for prefix, field in [('input ', 'equal_inputs'), ('permutation ', 'equal_permutations'),
                          ('oracle ', 'equal_oracle_cases')]:
        values = [[line for line in text if line.startswith(prefix)] for text in texts]
        same[field] = int(values[0] == values[1])
    rows = []
    for name in ['ge_guard_inline', 'eq_guard_inline']:
        a, b = [entry_text(gzip.decompress((p / (name + '-entry-disassembly.gz')).read_bytes()).decode())
                for p in [prior, out]]
        row = dict(entry=name, comparison='precheck_minus_implicit', **same,
                   equal_unlinked_text=int(a[0] == b[0]), equal_relocations=int(a[1] == b[1]))
        for label, report in [('implicit', old), ('precheck', now)]:
            elf = next(r for r in report['elf'] if r['entry'] == name)
            meta = report['jit'][name]
            stat = report['verification'][name]['statistics'][-1]
            for key, value in dict(elf_slots=elf['slots'], elf_instructions=elf['instructions'],
                                   elf_conditionals=elf['conditional_branches'],
                                   translated_slots=meta['translated_slots'], jit_bytes=meta['jit_bytes'],
                                   entry_jit_bytes=meta['functions'][0]['bytes'], **stat).items():
                row[label + '_' + key] = value
        for key in ['elf_slots', 'elf_instructions', 'elf_conditionals', 'translated_slots',
                    'jit_bytes', 'entry_jit_bytes', 'processed', 'total_states', 'peak_states']:
            row[key + '_delta'] = row['precheck_' + key] - row['implicit_' + key]
        rows.append(row)
    result = dict(prior_run=str(prior), current_run=str(out), rows=rows,
                  scope='postprocessing of two saved KVM runs; no timing or new guest baseline')
    (out / 'comparison.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode()))
    (out / 'compare.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    path = csv_dir / 'precheck-delta.csv'
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    assert path.stat().st_size <= 1000000
    print(json.dumps(rows, indent=2))
    print('precheck-delta.csv', len(rows), 'rows', path.stat().st_size, 'bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prior', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    compare(args.out, args.prior, args.csv_dir)
