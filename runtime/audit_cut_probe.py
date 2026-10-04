#!/usr/bin/env python3
"""Find selected cut objects whose loaded probe cannot reach a source body.

This is deliberately a narrow audit. Other probe shapes are unclassified;
their root reachability must be established by the matching guest or route.
"""

import argparse
import csv
from pathlib import Path
import re
import subprocess


def object_for(row):
    evidence = Path(row['evidence'].split(';', 1)[0])
    if evidence.parent.name != 'work' or evidence.name != row['id']:
        return None
    return evidence.parent.parent / 'objects' / (row['id'] + '.o')


def probe_status(disassembly):
    section = re.search(
        r'(?m)^Disassembly of section syscall:\n(.*?)(?=^Disassembly of section |\Z)',
        disassembly, re.S | re.M)
    if not section:
        return 'no_syscall_entry'
    entry = re.search(r'(?m)^\s*[0-9a-f]+ <f_probe_entry>:\n(.*)',
                      section[1], re.S)
    if not entry:
        return 'no_syscall_entry'
    lines = entry[1].splitlines()
    instructions = [line.strip() for line in lines
                    if re.match(r'^\s*[0-9a-f]+:\s', line)]
    calls = [line for line in instructions if re.search(r'\bcall\b', line)]
    # The observed dead entry only looks up p_entry_root, discards the
    # lookup result, writes -1 to r0, and exits. No source call is reachable.
    if (len(instructions) <= 10 and len(calls) == 1 and
            re.search(r'\bcall 0x1\b', calls[0]) and
            'R_BPF_64_64\tp_entry_root' in entry[1] and
            len(instructions) >= 2 and
            re.search(r'\bw0 = -0x1\b', instructions[-2]) and
            re.search(r'\bexit\b', instructions[-1])):
        return 'probe_only'
    return 'unclassified'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--coverage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--objdump', default='llvm-objdump')
    args = parser.parse_args()
    with args.coverage.open() as stream:
        selected = [row for row in csv.DictReader(stream, delimiter='\t')
                    if row['verified'] == 'pass']
    counts = {}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(('id', 'function', 'status', 'object'))
        for row in selected:
            obj = object_for(row)
            if obj is None or not obj.is_file():
                status = 'object_missing'
            else:
                disassembly = subprocess.check_output(
                    [args.objdump, '-dr', str(obj)], text=True)
                status = probe_status(disassembly)
            counts[status] = counts.get(status, 0) + 1
            writer.writerow((row['id'], row['function'], status, obj or ''))
    print('selected=' + str(len(selected)) + ' ' + ' '.join(
        f'{status}={count}' for status, count in sorted(counts.items())))


if __name__ == '__main__':
    main()
