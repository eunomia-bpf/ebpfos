#!/usr/bin/env python3
"""Join a complete matching-image verifier census to BTF route signatures."""

import argparse
import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

from generate import parse_btf, signature


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def rows(path):
    with path.open(newline='') as source:
        return list(csv.DictReader(source, delimiter='\t'))


def failure_class(detail):
    if 'expected one BTF FUNC' in detail:
        return 'missing BTF function'
    if 'by-value ' in detail:
        return detail.split('by-value ', 1)[1]
    if 'unsupported BTF type' in detail:
        return detail.rsplit(': ', 1)[-1]
    return detail


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canonical', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--coverage', type=Path)
    parser.add_argument('--inputs', type=Path,
                        help='M2 inputs.json; required with --coverage')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    canonical = json.loads(args.canonical.read_text())
    image = Path(canonical['image'])
    ir = Path(canonical['ir'])
    vmlinux = Path(canonical['vmlinux'])
    for path, expected in ((image, canonical['image_sha256']),
                           (ir, canonical['ir_sha256']),
                           (vmlinux, canonical['vmlinux_sha256'])):
        if digest(path) != expected:
            parser.error(f'{path}: canonical hash changed')
    functions = rows(args.canonical.parent / canonical['functions'])
    names = [row['function'] for row in functions]
    if len(names) != canonical['count'] or len(set(names)) != len(names):
        parser.error('canonical function table is incomplete or duplicated')
    verified = {}
    if args.coverage:
        if not args.inputs:
            parser.error('--inputs is required with --coverage')
        inputs = json.loads(args.inputs.read_text())
        if digest(Path(inputs['image'])) != canonical['image_sha256'] or (
                digest(Path(inputs['ir'])) != canonical['ir_sha256']):
            parser.error('M2 census uses another image or linked IR')
        coverage = rows(args.coverage)
        verified = {row['function']: row['verified'] for row in coverage}
        if len(coverage) != len(names) or set(verified) != set(names):
            parser.error('M2 census is incomplete or uses another function set')
    btf = parse_btf(subprocess.check_output(
        [str(args.bpftool), 'btf', 'dump', 'file', str(vmlinux), 'format', 'raw'],
        text=True))
    result = []
    for name in names:
        try:
            ret, params = signature(btf, name)
            abi, detail = 'supported', ret + ' (' + ', '.join(params) + ')'
        except (KeyError, ValueError) as error:
            abi, detail = 'unsupported', str(error)
        result.append((name, verified.get(name, 'not_run'), abi, detail))
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / 'eligibility.tsv').open('w', newline='') as output:
        writer = csv.writer(output, delimiter='\t')
        writer.writerow(('function', 'verified', 'abi', 'detail'))
        writer.writerows(result)
    selected = [name for name, status, abi, _ in result
                if status == 'pass' and abi == 'supported']
    (args.output / 'selected.txt').write_text(''.join(name + '\n' for name in selected))
    summary = {'functions': len(result), 'verified': sum(status == 'pass'
               for _, status, _, _ in result), 'abi_supported': sum(
               abi == 'supported' for _, _, abi, _ in result),
               'selected': len(selected),
               'excluded_verified': [name for name, status, abi, _ in result
                                     if status == 'pass' and abi != 'supported'],
               'abi_failures': dict(Counter(failure_class(detail)
                                    for _, _, abi, detail in result
                                    if abi != 'supported'))}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f"{summary['selected']} selected from {summary['verified']} verified; "
          f"{summary['abi_supported']}/{summary['functions']} BTF ABIs supported")


if __name__ == '__main__':
    main()
