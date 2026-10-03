#!/usr/bin/env python3
"""Generate BTF-typed L1 function stubs for integer-only kernel functions.

The source function is never rewritten.  Unsupported signatures fail closed;
pointer and aggregate arguments need a typed object contract before routing.
"""

import argparse
import re
import subprocess
from pathlib import Path


TYPE = re.compile(r"^\[(\d+)\] (\w+) '([^']*)' (.*)$")
PARAM = re.compile(r"^\s+'([^']*)' type_id=(\d+)$")


def parse_btf(text):
    types = {}
    for line in text.splitlines():
        match = TYPE.match(line)
        if match:
            ident, kind, name, attrs = match.groups()
            types[int(ident)] = [kind, name, attrs, []]
        elif types and (match := PARAM.match(line)):
            types[int(ident)][3].append((match[1], int(match[2])))
    return types


def scalar(types, ident, ret=False):
    seen = set()
    while ident not in seen:
        seen.add(ident)
        kind, _, attrs, _ = types[ident]
        if kind in ('TYPEDEF', 'CONST', 'VOLATILE', 'RESTRICT'):
            ident = int(re.search(r'type_id=(\d+)', attrs)[1])
            continue
        if kind != 'INT':
            raise ValueError(f'BTF type {ident} is {kind}, not an integer')
        size = int(re.search(r'size=(\d+)', attrs)[1])
        if size not in (1, 2, 4, 8) or (ret and size > 4):
            raise ValueError(f'unsupported integer size {size}')
        signed = 'SIGNED' in attrs
        return ('s' if signed else 'u') + str(size * 8)
    raise ValueError(f'cyclic BTF type {ident}')


def signature(types, symbol):
    funcs = [t for t in types.values() if t[0] == 'FUNC' and t[1] == symbol]
    if len(funcs) != 1:
        raise ValueError(f'{symbol}: expected one BTF FUNC, found {len(funcs)}')
    proto_id = int(re.search(r'type_id=(\d+)', funcs[0][2])[1])
    kind, _, attrs, params = types[proto_id]
    if kind != 'FUNC_PROTO' or len(params) > 12:
        raise ValueError(f'{symbol}: unsupported BTF prototype')
    ret = scalar(types, int(re.search(r'ret_type_id=(\d+)', attrs)[1]), ret=True)
    args = [scalar(types, ident) for _, ident in params]
    return ret, args


def generate(types, symbols, direct_ftrace=False):
    out = [
        '// SPDX-License-Identifier: GPL-2.0-only',
        '/* Generated from this image\'s vmlinux BTF. Do not edit. */',
        '#include <linux/compiler.h>',
        '#include <linux/ebpfos_function_route.h>',
        '#include <linux/init.h>',
        '',
    ]
    for number, symbol in enumerate(symbols):
        ret, args = signature(types, symbol)
        declarations = ', '.join(f'{arg} a{i}' for i, arg in enumerate(args)) or 'void'
        values = ', '.join(f'a{i}' for i in range(len(args)))
        call = f'({values})'
        fnptr = f'{ret} (*)({", ".join(args) or "void"})'
        if direct_ftrace:
            out += trampoline(number)
        out += [
            f'static struct ebpfos_function_route *route_{number};',
            f'static noinline notrace {ret} stub_{number}({declarations})',
            '{',
            f'\tu64 args[12] = {{ {values} }};',
            '\tu32 result;',
            f'\tif (ebpfos_function_route_call(route_{number}, args, &result))',
            f'\t\treturn ({ret})result;',
            f'\tresult = (({fnptr})ebpfos_function_route_native(route_{number})){call};',
            '\t/* Keep the fallback call site inside this stub for ftrace. */',
            '\tbarrier();',
            f'\treturn ({ret})result;',
            '}',
            f'static int __init register_{number}(void)',
            '{',
            (registration(symbol, number) if direct_ftrace else
             f'\treturn ebpfos_function_route_register("{symbol}", stub_{number}, &route_{number});'),
            '}',
            f'late_initcall(register_{number});',
            '',
        ]
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--direct-ftrace', action='store_true',
                        help='emit x86-64 direct-ftrace entry trampolines')
    parser.add_argument('symbols', nargs='+')
    args = parser.parse_args()
    raw = subprocess.check_output(
        [str(args.bpftool), 'btf', 'dump', 'file', str(args.vmlinux), 'format', 'raw'],
        text=True,
    )
    args.output.write_text(generate(parse_btf(raw), args.symbols))


if __name__ == '__main__':
    main()
