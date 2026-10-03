#!/usr/bin/env python3
"""Link a real-argument raw-tracepoint entry to an admitted scalar function IR.

Input is the already lowered ABI module for the matching kernel image.  The
old zero-argument load probe is dead-stripped; the source function is intact.
"""

import argparse
import re
import subprocess
from pathlib import Path

from generate import parse_btf, signature


def build_entry(ir, symbol, ret, args):
    escaped = re.escape(symbol)
    match = re.search(rf'^define\s+.*?\b(fastcc\s+)?i\d+\s+@{escaped}\(', ir, re.M)
    if not match:
        raise ValueError(f'{symbol}: definition missing from lowered IR')
    calling = match[1] or ''
    llvm_type = lambda t: 'i' + t[1:]
    decl = ', '.join(llvm_type(arg) for arg in args)
    out = [
        '; Generated real-argument entry. The native function body is unchanged.',
        'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"',
        'target triple = "bpf"',
        f'declare {calling}{llvm_type(ret)} @{symbol}({decl})',
        'define i32 @ebpfos_function_entry(ptr %ctx) section "raw_tracepoint/ebpfos_function" {',
    ]
    values = []
    for index, arg in enumerate(args):
        out += [
            f'  %p{index} = getelementptr i64, ptr %ctx, i64 {index}',
            f'  %v{index} = load i64, ptr %p{index}, align 8',
        ]
        value = f'%v{index}'
        if arg != 'u64' and arg != 's64':
            out.append(f'  %a{index} = trunc i64 {value} to {llvm_type(arg)}')
            value = f'%a{index}'
        values.append(f'{llvm_type(arg)} {value}')
    out.append(f'  %result = call {calling}{llvm_type(ret)} @{symbol}({", ".join(values)})')
    if ret not in ('u32', 's32'):
        out.append(f'  %return = zext {llvm_type(ret)} %result to i32')
        result = '%return'
    else:
        result = '%result'
    out += [f'  ret i32 {result}', '}', '']
    return '\n'.join(out)


def run(*cmd):
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--abi', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('symbol')
    args = parser.parse_args()
    btf = subprocess.check_output(
        [str(args.bpftool), 'btf', 'dump', 'file', str(args.vmlinux), 'format', 'raw'],
        text=True,
    )
    ret, params = signature(parse_btf(btf), args.symbol)
    ir = subprocess.check_output(['llvm-dis', '-o', '-', str(args.abi)], text=True)
    work = args.output.parent
    entry = work / 'function-entry.ll'
    linked = work / 'function-linked.bc'
    trimmed = work / 'function-trimmed.bc'
    entry.write_text(build_entry(ir, args.symbol, ret, params))
    run('llvm-link', str(args.abi), str(entry), '-o', str(linked))
    run('opt', '-passes=internalize,globaldce,verify',
        '-internalize-public-api-list=ebpfos_function_entry,f_probe_license,p_entry_root,ebpfos_component_arena',
        str(linked), '-o', str(trimmed))
    compiled = subprocess.run(
        ['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
         str(trimmed), '-o', str(args.output)], capture_output=True, text=True)
    if compiled.returncode:
        if 'Not supported instr: <MCInst 26>' not in compiled.stderr:
            raise RuntimeError(compiled.stderr)
        assembly = work / 'function-entry.s'
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=asm',
            str(trimmed), '-o', str(assembly))
        # LLVM 18 prints ALU32 moves with a 64-bit destination in this path.
        # Spelling both operands as w registers preserves the ALU32 encoding.
        fixed = re.sub(r'(?m)^([ \t]*)r(\d+) = w(\d+)([ \t]*(?:#.*)?)$',
                       r'\1w\2 = w\3\4', assembly.read_text())
        assembly.write_text(fixed)
        run('llvm-mc', '-triple=bpf', '-mcpu=v3', '-filetype=obj',
            str(assembly), '-o', str(args.output))


if __name__ == '__main__':
    main()
