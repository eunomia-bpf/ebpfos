#!/usr/bin/env python3
"""Inspect the same native entries before LLVM optimizations; host diagnostics only."""
import argparse
import csv
import gzip
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    # Preserve the diagnostic source alongside the already retained timed fixture.
    (args.out / 'inspect.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), compresslevel=6))
    rows = []
    for style in ['inline', 'shared']:
        for dispatch in ['plain', 'hint']:
            name = dispatch + '_' + style
            argv = ['clang-18', '-O2', '-g', '-fno-jump-tables', '-DHINT=' + str(int(dispatch == 'hint')),
                    '-Ddata=native_data', '-DPREFIX=' + style + '_', '-DENTRY=' + name + '_entry',
                    '-Xclang', '-disable-llvm-passes', '-S', '-emit-llvm', str(HERE / 'entries.c'), '-o', '-']
            result = subprocess.run(argv, capture_output=True, text=True)
            raw = json.dumps(dict(argv=argv, rc=result.returncode)) + '\n' + result.stdout + result.stderr
            (args.out / (name + '-frontend-ir.gz')).write_bytes(gzip.compress(raw.encode(), compresslevel=6))
            result.check_returncode()
            calls = re.findall(r'\bcall[^\n]*@llvm\.expect\.with\.probability[^\n]*', result.stdout)
            rows.append(dict(entry=name + '_entry', dispatch=dispatch, style=style, host_build_rc=result.returncode,
                             expect_calls=len(calls), probability_values=';'.join(re.findall(r'double ([^,)]+)', '\n'.join(calls)))))
    with (args.csv_dir / 'frontend.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    assert sum(p.stat().st_size for p in args.csv_dir.glob('*.csv')) <= 1_000_000
    print(json.dumps(rows, indent=2))


if __name__ == '__main__': main()
