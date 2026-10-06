#!/usr/bin/env python3
"""Paired KVM write-authority tests of already emitted real source bodies.

This orchestrates C++ authority emission and the ordinary unified loader.
The only generated test data is a deliberately wrong-width permission list.
"""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('build', 'image', 'btf', 'libbpf', 'entries', 'field-tool', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--permissions', type=Path,
                        default=Path(__file__).with_name('write-permissions.tsv'))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    args.work.mkdir(parents=True, exist_ok=True)
    exact = args.out / 'exact-fields'
    with (args.out / 'field-tool.log').open('w') as log:
        subprocess.run([args.field_tool, args.btf, args.build, args.permissions, exact],
                       check=True, stdout=log, stderr=subprocess.STDOUT)
    shutil.copy2(args.permissions, args.out / 'permissions.tsv')
    wrong = args.out / 'wrong-width-fields'
    wrong.mkdir()
    for path in exact.glob('*.tsv'):
        if not path.stem.isdecimal():
            continue
        with path.open() as stream:
            rows = list(csv.reader(stream, delimiter='\t'))
        # Negative test data only. The exact declarations above come from C++.
        for row in rows:
            row[2] = '4' if row[2] == '8' else '8'
        with (wrong / path.name).open('w') as stream:
            csv.writer(stream, delimiter='\t', lineterminator='\n').writerows(rows)
    base = [sys.executable, str(ROOT / 'runtime/run_unified_load.py'),
            '--image', str(args.image), '--libbpf', str(args.libbpf), '--component',
            '--build', str(args.build)]
    summaries = {}
    for mode, fields in [('no-grants', None), ('wrong-width', wrong), ('exact', exact),
                         ('composed', exact)]:
        command = [*base, '--work', str(args.work), '--out', str(args.out / mode)]
        if fields:
            command += ['--field-declarations', str(fields)]
        if mode == 'composed':
            command += ['--admitted', str(args.out / 'exact/stock-loads.tsv'),
                        '--entry-reports', str(args.entries)]
        (args.out / (mode + '-command.json')).write_text(json.dumps(command, indent=2) + '\n')
        with (args.out / (mode + '-driver.log')).open('w') as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
        summaries[mode] = json.loads((args.out / mode / 'load-summary.json').read_text())
        print(mode, json.dumps(summaries[mode]), flush=True)
    (args.out / 'paired-summary.json').write_text(json.dumps(summaries, indent=2) + '\n')


if __name__ == '__main__':
    main()
