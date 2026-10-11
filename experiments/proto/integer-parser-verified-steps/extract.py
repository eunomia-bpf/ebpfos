#!/usr/bin/env python3
"""Extract retained parser KVM evidence; no guest or compiler invocation."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    args = parser.parse_args()
    raw = args.raw
    def read(name):
        return gzip.decompress((raw / (name + '.gz')).read_bytes()).decode()
    for mode in ('native', 'compiled'):
        assert read(mode + '/control.rc').strip() == '0'
    native = list(csv.DictReader(io.StringIO(read('native/cases.csv'))))
    cases = list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
    assert len(native) == 544 and len(cases) == 1632
    assert all(int(r['errors']) == 0 for r in native)
    error_fields = [k for k in cases[0] if k.endswith('_errors')]
    assert all(int(r[k]) == 0 for r in cases for k in error_fields)
    for r in cases:
        n = native[int(r['id'])]
        assert r['returned'] == n['returned'] and r['value'] == n['value']
    admissions = list(csv.DictReader(io.StringIO(read('compiled/admission.csv'))))
    rows = []
    for a in admissions:
        q = int(a['quantum'])
        log = read(f'compiled/{q}-verifier.log')
        stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', log)
        assert stats
        processed, limit, maximum, total, peak = map(int, stats[-1])
        assert limit == 1000000
        selected = [r for r in cases if int(r['quantum']) == q]
        rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],record_bytes=int(a['record_slots'])*8,
                         processed=processed,limit=limit,max_states_per_insn=maximum,total_states=total,peak_states=peak,
                         independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),
                         cases=len(selected),pending=sum(int(r['pending']) for r in selected),calls=sum(int(r['calls']) for r in selected),errors=0,
                         rejection='8193 pending jumps' if not q else '',raw=str(raw)))
    for name, records in [('measurements.csv', rows), ('cases.csv', cases), ('native.csv', native)]:
        with (HERE / name).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
    print(f'{len(native)} native cases; {len(cases)} stock-JIT comparisons, zero errors')


if __name__ == '__main__':
    main()
