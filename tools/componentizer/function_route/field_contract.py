#!/usr/bin/env python3
"""Stage a source function's single scalar struct-field store through L1.

Only direct, byte-aligned fields on a nocapture argument are accepted.  The
source may read other fields and call pure arithmetic intrinsics, but may not
have another write or an external side effect.
"""

import argparse
import json
import re
import subprocess
from pathlib import Path

from generate import parse_btf, signature


def _size(types, ident):
    seen = set()
    while ident and ident not in seen:
        seen.add(ident)
        kind, _, attrs, _ = types[ident]
        if kind in ('TYPEDEF', 'CONST', 'VOLATILE', 'RESTRICT'):
            ident = int(re.search(r'type_id=(\d+)', attrs)[1])
        elif kind in ('INT', 'ENUM', 'ENUM64'):
            return int(re.search(r'size=(\d+)', attrs)[1])
        else:
            return None
    return None


def _body(ir, symbol):
    definition = re.search(
        rf'(?m)^define\s+[^\n]*@{re.escape(symbol)}\(([^\n]*)\)[^\n]*\{{', ir)
    if not definition:
        return None
    end = re.search(r'(?m)^}\s*$', ir[definition.end():])
    if not end:
        return None
    body = ir[definition.end():definition.end() + end.start()]
    return definition, '\n'.join(line for line in body.splitlines()
                                  if '@llvm.dbg.' not in line)


def contract(ir, symbol, btf):
    found = _body(ir, symbol)
    if not found:
        return None
    definition, body = found
    ret, args = signature(btf, symbol)
    params = [part.strip() for part in definition[1].split(',')]
    if len(params) != len(args) or '*' in ret:
        return None
    if re.search(r'\b(?:atomicrmw|cmpxchg|fence|invoke|callbr)\b', body):
        return None
    for line in body.splitlines():
        if not re.search(r'\bcall\b', line):
            continue
        call = re.search(r'\bcall\s+[^\n]*?@([\w.$]+)\(', line)
        if not call or not re.fullmatch(
                r'llvm\.(?:umin|umax|smin|smax)\.i\d+', call[1]):
            return None
    stores = re.findall(r'(?m)^\s*store\s+i(8|16|32|64)\s+([^,]+),\s+ptr\s+(%[\w.$-]+)\b[^\n]*$', body)
    if (len(stores) != 1 or len(re.findall(r'(?m)^\s*store\b', body)) != 1 or
            re.search(r'\b(?:memcpy|memmove|memset)\b', body)):
        return None
    width, _, dest = stores[0]
    for index, (arg, param) in enumerate(zip(args, params)):
        struct = re.fullmatch(r'struct ([A-Za-z_]\w*) \*', arg)
        root = re.search(r'%[\w.$-]+$', param)
        if not struct or not root or 'nocapture' not in param:
            continue
        structs = [t for t in btf.values() if t[0] == 'STRUCT' and t[1] == struct[1]]
        if len(structs) != 1:
            continue
        geps = re.findall(
            rf'(?m)^\s*(%[\w.$-]+) = getelementptr inbounds '
            rf'%struct\.{struct[1]}, ptr {re.escape(root[0])}, i64 0, i32 (\d+)\b',
            body)
        for pointer, field in geps:
            if pointer != dest or int(field) >= len(structs[0][3]):
                continue
            _, member_type, bits = structs[0][3][int(field)]
            size = _size(btf, member_type)
            if bits % 8 or size != int(width) // 8:
                continue
            # Neither the argument nor the field address may escape the
            # explicit GEP/load/store path.  This rules out hidden writes.
            root_use = re.escape(root[0]) + r'(?![\w.$-])'
            dest_use = re.escape(dest) + r'(?![\w.$-])'
            if any(not (re.match(r'\s*%[\w.$-]+ = getelementptr inbounds ', line)
                        or re.match(r'\s*%[\w.$-]+ = load ', line))
                   for line in body.splitlines() if re.search(root_use, line)):
                continue
            if sum(bool(re.search(dest_use, line)) for line in body.splitlines()) != 2:
                continue
            return [index, bits // 8, size]
    return None


def stage_store(ir, symbol, field):
    """Replace the admitted store with the generated contract effect call."""
    found = _body(ir, symbol)
    if not found:
        raise ValueError(f'{symbol}: source body missing')
    definition, _ = found
    tail = ir[definition.end():]
    end = re.search(r'(?m)^}\s*$', tail)
    body = tail[:end.start()]
    match = re.search(
        r'(?m)^(\s*)store i(8|16|32|64) ([^,]+), ptr (%[\w.$-]+)(?:,|\s)[^\n]*$',
        body)
    if not match or int(match[2]) // 8 != field[2]:
        raise ValueError(f'{symbol}: field store changed after recognition')
    value = match[3]
    dbg = re.search(r'!dbg !\d+', match[0])
    location = f', {dbg[0]}' if dbg else ''
    replacement = ''
    if field[2] < 8:
        replacement = (f'{match[1]}%ebpfos_field_value = zext i{match[2]} '
                       f'{value} to i64{location}\n')
        value = '%ebpfos_field_value'
    replacement += (f'{match[1]}call void @ebpfos_function_field_writeback'
                    f'(i64 {value}){location}')
    body = body[:match.start()] + replacement + body[match.end():]
    insert = 'declare void @ebpfos_function_field_writeback(i64)\n'
    return ir[:definition.end()] + body + tail[end.start():] + '\n' + insert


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
    found = {name: field for name in args.symbols
             if (field := contract(ir, name, btf))}
    args.output.write_text(json.dumps(found, indent=2) + '\n')


if __name__ == '__main__':
    main()
