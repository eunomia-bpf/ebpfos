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


def object_for(row, objects=None):
    if objects is not None:
        return objects / (row['id'] + '.o')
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
                    if re.match(r'^\s*[0-9a-f]+:\t[0-9a-f]{2} ', line)]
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
    # A repeated root-map probe can retain no source instructions while
    # branching on whether its diagnostic map lookups succeeded. Accept only
    # constant/register moves, stack keys, those lookups, and the return.
    operations = [line.split('\t')[-1] for line in instructions]
    allowed = (
        r'[wr]\d+ = (?:-?0x[0-9a-f]+(?: ll)?|[wr]\d+)',
        r'r\d+ \+= -0x[0-9a-f]+',
        r'\*\(u32 \*\)\(r10 - 0x[0-9a-f]+\) = [wr]\d+',
        r'call 0x1',
        r'if r0 == 0x0 goto [^\n]+',
        r'exit',
    )
    if (1 <= len(calls) <= 3 and len(instructions) <= 25 and
            entry[1].count('R_BPF_64_64\tp_entry_root') == len(calls) and
            all(re.fullmatch(r'call 0x1', line.split('\t')[-1]) for line in calls) and
            all(any(re.fullmatch(pattern, operation) for pattern in allowed)
                for operation in operations)):
        return 'probe_only'
    return 'unclassified'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--coverage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--objects', type=Path,
                        help='published cut object directory, named by function ID')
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
            obj = object_for(row, args.objects)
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
