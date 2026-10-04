#!/usr/bin/env python3
"""Infer a concrete BTF pointee for a read-only void * source argument."""

import argparse
import json
import re
import subprocess
from pathlib import Path

from generate import parse_btf, signature, tagged_pointer_args


def refinements(ir, symbol, btf):
    _, args = signature(btf, symbol)
    tagged = tagged_pointer_args(btf, symbol)
    definition = re.search(
        rf'(?m)^define\s+[^\n]*@{re.escape(symbol)}\(([^\n]*)\)[^\n]*\{{', ir)
    if not definition:
        return {}
    params = [part.strip() for part in definition[1].split(',')]
    if len(params) != len(args):
        return {}
    body = ir[definition.end():]
    end = re.search(r'(?m)^}\s*$', body)
    if not end:
        return {}
    body = '\n'.join(line for line in body[:end.start()].splitlines()
                     if '@llvm.dbg.' not in line)
    result = {}
    for index, (arg, param) in enumerate(zip(args, params)):
        if index in tagged:
            continue
        if arg != 'void *' or not re.search(r'\breadonly\b', param):
            continue
        name = re.search(r'%[\w.$-]+$', param)
        if not name:
            continue
        root = re.escape(name[0]) + r'(?![\w.$-])'
        types = set(re.findall(
            rf'(?m)^\s*%[\w.$-]+ = getelementptr(?: inbounds)? '
            rf'%struct\.([\w.$-]+), ptr {root}(?:,|\s*$)', body))
        if len(types) != 1:
            continue
        typename = next(iter(types))
        if not re.fullmatch(r'[A-Za-z_]\w*', typename):
            continue
        if len([t for t in btf.values()
                if t[0] == 'STRUCT' and t[1] == typename]) != 1:
            continue
        # A byte GEP or pointer escape could denote a different object type.
        uses = [line for line in body.splitlines() if re.search(root, line)]
        if any(not (re.match(rf'\s*%[\w.$-]+ = getelementptr(?: inbounds)? '
                             rf'%struct\.{typename}, ptr {root}(?:,|\s*$)', line) or
                    re.match(rf'\s*%[\w.$-]+ = load (?:i\d+|ptr), ptr {root}(?:,|\s*$)', line))
               for line in uses):
            continue
        fields = re.findall(
            rf'(?m)^\s*(%[\w.$-]+) = getelementptr(?: inbounds)? '
            rf'%struct\.{typename}, ptr {root}(?:,|\s*$)', body)
        escaped_fields = [re.escape(field) + r'(?![\w.$-])' for field in fields]
        invalid_field_use = False
        for line in body.splitlines():
            for field, escaped in zip(fields, escaped_fields):
                rhs = re.sub(r'^\s*' + escaped + r'\s*=\s*', '', line)
                if re.search(escaped, rhs) and not re.match(
                        r'\s*%[\w.$-]+ = load (?:i\d+|ptr), ptr ' +
                        escaped + r'(?:,|\s*$)', line):
                    invalid_field_use = True
        if invalid_field_use:
            continue
        result[str(index)] = f'struct {typename} *'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--ir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('symbols', nargs='+')
    args = parser.parse_args()
    btf = parse_btf(subprocess.check_output(
        [str(args.bpftool), 'btf', 'dump', 'file', str(args.vmlinux), 'format', 'raw'],
        text=True))
    ir = subprocess.check_output(['llvm-dis', '-o', '-', str(args.ir)], text=True)
    found = {name: value for name in args.symbols
             if (value := refinements(ir, name, btf))}
    args.output.write_text(json.dumps(found, indent=2) + '\n')


if __name__ == '__main__':
    main()
