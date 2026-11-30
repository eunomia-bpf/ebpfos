"""Bodies, private copies, tiers and x86 code bytes of an export manifest.

usage: python3 archive/experiments/private-copies/code_bytes.py MANIFEST [--label NAME] [--csv OUT]
A body is one manifest row; a private copy is a row named
<function>__batch_<b>_entry_<n>. Code bytes are the executable section bytes
of each row's JIT object (inputs/export/batch-*/objects/*.o).
"""
import argparse
import collections
import json
import re
import struct

COPY = re.compile(r'^(.*)__batch_\d+_entry_\d+$')


def executable_bytes(path, cache={}):
    if path not in cache:
        with open(path, 'rb') as stream:
            data = stream.read()
        shoff, = struct.unpack_from('<Q', data, 0x28)
        shentsize, shnum = struct.unpack_from('<HH', data, 0x3A)
        total = 0
        for index in range(shnum):
            flags, = struct.unpack_from('<Q', data, shoff + index*shentsize + 8)
            size, = struct.unpack_from('<Q', data, shoff + index*shentsize + 32)
            if flags & 0x4:
                total += size
        cache[path] = total
    return cache[path]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('manifest')
    parser.add_argument('--label', default='')
    parser.add_argument('--csv')
    args = parser.parse_args()
    rows = json.load(open(args.manifest))
    counts = collections.Counter()
    code = collections.Counter()
    tiers = collections.Counter()
    copied = set()
    for row in rows:
        match = COPY.match(row['function'])
        kind = 'copy' if match else 'entry'
        if match:
            copied.add(match.group(1))
        counts[kind] += 1
        code[kind] += executable_bytes(row['object'])
        if kind == 'entry':
            tiers[row['tier']] += 1
    summary = dict(label=args.label, bodies=len(rows), entries=counts['entry'], copies=counts['copy'],
                   copied_functions=len(copied), entry_code_bytes=code['entry'],
                   all_code_bytes=code['entry']+code['copy'],
                   **{'entries_'+tier: count for tier, count in sorted(tiers.items())})
    print(json.dumps(summary))
    if args.csv:
        with open(args.csv, 'a') as stream:
            stream.write(','.join(f'{key}={value}' for key, value in summary.items())+'\n')


if __name__ == '__main__':
    main()
