"""Private copies and BPF code bytes of sample units, before and after.

usage: python3 archive/experiments/private-copies/sample_compare.py --tree TREE
           --before PREPARED --after PREPARED --selection JSON --out TSV
For each selected function's unit: copies = functions defined in the
packaged load.bc and absent from the unit's own lowered.bc (the root
excluded); code = bytes of executable sections in program.o. BEFORE and
AFTER are census output folders (inputs/prepared or a scratch census).
"""
import argparse
import json
import subprocess
from pathlib import Path


def defined(path):
    if not path.is_file():
        return None
    output = subprocess.run(['llvm-nm-18', '--defined-only', '--format=posix', str(path)],
                            capture_output=True, text=True).stdout
    return {line.split()[0] for line in output.splitlines()
            if len(line.split()) > 1 and line.split()[1] in 'TtWw'}


def code_bytes(path):
    if not path.is_file():
        return None
    output = subprocess.run(['llvm-readelf-18', '-S', '--wide', str(path)],
                            capture_output=True, text=True).stdout
    total = 0
    for line in output.splitlines():
        fields = line.replace('[ ', '[').split()
        if len(fields) > 7 and fields[0].startswith('[') and 'X' in fields[7]:
            total += int(fields[5], 16)
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    wanted = set(json.loads(args.selection.read_text())['functions'])
    units = {row['function']: row['name'] for row in json.loads((args.tree/'src/index.json').read_text())
             if row['function'] in wanted}
    rows = []
    for function, unit in sorted(units.items()):
        own = defined(args.tree/'units'/unit/'lowered.bc') or set()
        row = dict(unit=unit, function=function)
        for label, folder in (('before', args.before), ('after', args.after)):
            load = defined(folder/unit/'load.bc')
            row[label+'_copies'] = '' if load is None else len(load-own-{function})
            code = code_bytes(folder/unit/'program.o')
            row[label+'_code'] = '' if code is None else code
        rows.append(row)
    with open(args.out, 'w') as stream:
        stream.write('\t'.join(rows[0])+'\n')
        for row in rows:
            stream.write('\t'.join(str(value) for value in row.values())+'\n')
    both = [row for row in rows if row['before_copies'] != '' and row['after_copies'] != '']
    print('units', len(rows), 'with both', len(both))
    for key in ('copies', 'code'):
        before = sum(row['before_'+key] for row in both)
        after = sum(row['after_'+key] for row in both)
        print(key, 'before', before, 'after', after)
    print('units whose copies dropped', sum(1 for row in both if row['after_copies'] < row['before_copies']),
          'rose', sum(1 for row in both if row['after_copies'] > row['before_copies']))


if __name__ == '__main__':
    main()
