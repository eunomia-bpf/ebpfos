#!/usr/bin/env python3
"""Select stock-verified functions whose BTF ABI fits generated route stubs."""

import argparse
import csv
from pathlib import Path
import subprocess
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       'tools/componentizer/function_route'))
from generate import parse_btf, signature  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--coverage', type=Path, required=True)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    types = parse_btf(subprocess.check_output(
        [str(args.bpftool), 'btf', 'dump', 'file', str(args.vmlinux),
         'format', 'raw'], text=True))
    with args.coverage.open() as stream:
        verified = [row['function'] for row in csv.DictReader(stream, delimiter='\t')
                    if row['verified'] == 'pass']
    selected, unsupported = [], []
    for name in verified:
        try:
            signature(types, name)
            selected.append(name)
        except ValueError as error:
            unsupported.append((name, str(error)))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'selected.txt').write_text(''.join(name + '\n' for name in selected))
    with (args.out / 'unsupported.tsv').open('w') as stream:
        stream.write('function\treason\n')
        for name, reason in unsupported:
            stream.write(f'{name}\t{reason}\n')
    print(f'verified={len(verified)} btf_routable={len(selected)} '
          f'unsupported={len(unsupported)}')


if __name__ == '__main__':
    main()
