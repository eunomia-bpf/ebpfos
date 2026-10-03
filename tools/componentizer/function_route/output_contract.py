#!/usr/bin/env python3
"""Recognize complete, write-only struct outputs for a routed source function.

This deliberately accepts only a single pointer argument and a final block
that writes every 64-bit word before its sole return. Other effects continue
to use the native fallback.
"""

import argparse
import json
import re
import subprocess
from pathlib import Path

from generate import parse_btf, signature


def contract(ir, symbol, btf):
    ret, args = signature(btf, symbol)
    pointers = [i for i, arg in enumerate(args) if '*' in arg]
    if ret != 'void' or len(pointers) != 1:
        return None
    index = pointers[0]
    match = re.search(rf'(?m)^define\s+[^\n]*@{re.escape(symbol)}\(([^\n]*)\)[^\n]*\{{', ir)
    if not match:
        return None
    params = [part.strip() for part in match[1].split(',')]
    if len(params) != len(args) or not re.search(r'\bnocapture\b', params[index]) or not re.search(r'\bwriteonly\b', params[index]):
        return None
    name = re.search(r'%[\w.$-]+$', params[index])
    typename = re.fullmatch(r'struct (\w+) \*', args[index])
    if not name or not typename:
        return None
    structs = [t for t in btf.values() if t[0] == 'STRUCT' and t[1] == typename[1]]
    if len(structs) != 1:
        return None
    size = int(re.search(r'size=(\d+)', structs[0][2])[1])
    if not 8 <= size <= 32 or size % 8:
        return None
    body = ir[match.end():]
    body = body[:re.search(r'(?m)^}\s*$', body).start()]
    if len(re.findall(r'\bret\s+void\b', body)) != 1:
        return None
    last = body[:body.rfind('ret void')].split('\n\n')[-1]
    # LLVM labels are line based; use the block containing the sole return.
    labels = list(re.finditer(r'(?m)^[\w.$-]+:\s', body))
    if labels:
        last = body[labels[-1].end():]
    members = structs[0][3]
    offsets = {name[0]: 0}
    for ptr, base, field in re.findall(
            rf'(?m)^\s*(%[\w.$-]+) = getelementptr inbounds '
            rf'%struct\.{re.escape(typename[1])}, ptr (%[\w.$-]+), i64 0, i32 (\d+)',
            last):
        if base == name[0]:
            field = int(field)
            if field >= len(members) or len(members[field]) != 3 or members[field][2] % 8:
                return None
            offsets[ptr] = members[field][2] // 8
    stores = set()
    for dest in re.findall(r'(?m)^\s*store i64 [^\n]*?, ptr (%[\w.$-]+),', last):
        if dest in offsets:
            stores.add(offsets[dest])
    if stores != set(range(0, size, 8)):
        return None
    # An entry bound leaves loop-heavy out-of-range calls on the native path.
    # The source loops stay intact and still pass the stock verifier or fail.
    steps = set(int(value) for value in re.findall(r'\badd i64 [^\n]*?, (-\d{4,})\b', body))
    positives = set(int(value) for value in re.findall(r'\badd i64 [^\n]*?, (\d{4,})\b', body))
    paired = sorted(-step for step in steps if -step in positives)
    return [index, size, 4 * paired[0]] if paired else [index, size]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--ir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('symbols', nargs='+')
    args = parser.parse_args()
    btf = parse_btf(subprocess.check_output(
        [str(args.bpftool), 'btf', 'dump', 'file', str(args.vmlinux), 'format', 'raw'], text=True))
    ir = subprocess.check_output(['llvm-dis', '-o', '-', str(args.ir)], text=True)
    found = {name: value for name in args.symbols if (value := contract(ir, name, btf))}
    args.output.write_text(json.dumps(found, indent=2) + '\n')


if __name__ == '__main__':
    main()
