#!/usr/bin/env python3
"""Find pointer results that are exactly one original pointer argument."""

import argparse
import json
import re
import subprocess
from pathlib import Path

from generate import parse_btf, signature


def contract(ir, symbol, btf):
    ret, args = signature(btf, symbol)
    if '*' not in ret:
        return None
    match = re.search(rf'(?m)^define\s+[^\n]*@{re.escape(symbol)}\(([^\n]*)\)[^\n]*\{{', ir)
    if not match:
        return None
    params = [part.strip() for part in match[1].split(',')]
    if len(params) != len(args):
        return None
    body = ir[match.end():]
    end = re.search(r'(?m)^}\s*$', body)
    if not end:
        return None
    returns = re.findall(r'(?m)^\s*ret ptr (%[\w.$-]+)\b', body[:end.start()])
    if len(returns) != 1 or len(re.findall(r'(?m)^\s*ret\b', body[:end.start()])) != 1:
        return None
    for index, (param, arg) in enumerate(zip(params, args)):
        if arg == 'void *' and ' returned ' in f' {param} ' and ' readnone ' in f' {param} ':
            name = re.search(r'%[\w.$-]+$', param)
            if name and returns[0] == name[0]:
                return index
    return None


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
    found = {name: value for name in args.symbols
             if (value := contract(ir, name, btf)) is not None}
    args.output.write_text(json.dumps(found, indent=2) + '\n')


if __name__ == '__main__':
    main()
