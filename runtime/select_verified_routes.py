#!/usr/bin/env python3
"""Select stock-verified functions whose BTF ABI fits generated route stubs."""

import argparse
import csv
from pathlib import Path
import re
import subprocess
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       'tools/componentizer/function_route'))
from generate import parse_btf, signature  # noqa: E402


def enabled_from_log(log, candidates):
    # Kernel printk can split an ENABLED line on the shared serial console.
    # The final provider summary independently identifies active providers.
    enabled = {name for name in re.findall(
        r'(?m)^COMPOSED_ENABLED symbol=(\S+)', log) if name in candidates}
    for name, provider in re.findall(
            r'(?m)^COMPOSED_PROVIDER symbol=(\S+)\b[^\n]*\bprovider=(\d+)\b',
            log):
        if int(provider):
            if name not in candidates:
                raise ValueError(f'guest enabled an object outside this verified selection: {name}')
            enabled.add(name)
    results = re.findall(r'(?m)^COMPOSED_RESULT\b[^\n]*\bsubstituted=(\d+)\b',
                         log)
    if not results or len(enabled) != int(results[-1]):
        raise ValueError('guest provider list does not match substituted count')
    return enabled


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--coverage', type=Path, required=True)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--objects', type=Path, action='append', default=[],
                        help='directories containing route-compiled <function>.o files')
    parser.add_argument('--enabled-log', type=Path,
                        help='composed guest log used to select loaded providers')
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
    objects = {}
    for name in selected:
        for directory in args.objects:
            candidate = directory / (name + '.o')
            if candidate.is_file():
                objects[name] = candidate.resolve()
                break
    if args.objects:
        folder = args.out / 'objects'
        folder.mkdir(exist_ok=True)
        for name, path in objects.items():
            link = folder / (name + '.o')
            if not link.is_symlink():
                link.symlink_to(path)
            elif link.resolve() != path:
                raise ValueError(f'{name}: object link changed')
    enabled = set()
    if args.enabled_log:
        enabled = enabled_from_log(args.enabled_log.read_text(errors='replace'),
                                   objects.keys())
        folder = args.out / 'admitted-objects'
        folder.mkdir(exist_ok=True)
        for name in enabled:
            link = folder / (name + '.o')
            if not link.is_symlink():
                link.symlink_to(objects[name])
            elif link.resolve() != objects[name]:
                raise ValueError(f'{name}: admitted object link changed')
    print(f'verified={len(verified)} btf_routable={len(selected)} '
          f'unsupported={len(unsupported)} route_objects={len(objects)} '
          f'guest_enabled={len(enabled)}')


if __name__ == '__main__':
    main()
