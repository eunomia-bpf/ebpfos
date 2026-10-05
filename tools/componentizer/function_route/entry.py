#!/usr/bin/env python3
"""Link a real-argument raw-tracepoint entry to an admitted function IR.

Input is the already lowered ABI module for the matching kernel image.  The
old zero-argument load probe is dead-stripped; the source function is intact.
"""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

from generate import (arg_kfunc, arg_word_kfunc, parse_btf, result_kfunc,
                      signature, tagged_pointer_args, writeback_kfunc,
                      field_kfunc)
from field_contract import contract as infer_field_contract, stage_store


def build_entry(ir, symbol, ret, args, needed_pointer_args=None,
                nullable_checked_pointers=True, output_contract=None,
                identity_result_arg=None, address_args=()):
    pair_result = ret == 'struct ebpfos_route_pair64'
    if pair_result and (output_contract or identity_result_arg is not None):
        raise ValueError(f'{symbol}: pair result cannot share an output contract')
    copyin_words = bool(output_contract and len(output_contract) == 3 and
                        output_contract[2] == 'copyin_words')
    copyin = bool(output_contract and len(output_contract) == 3 and
                  output_contract[2] in ('copyin', 'copyin_words'))
    escaped = re.escape(symbol)
    match = re.search(
        rf'^define\s+.*?(fastcc\s+)?(\{{ i64, i64 \}}|i\d+|ptr|void)\s+@{escaped}\(',
        ir, re.M)
    if not match:
        raise ValueError(f'{symbol}: definition missing from lowered IR')
    if pair_result and match[2] != '{ i64, i64 }':
        raise ValueError(f'{symbol}: BTF pair disagrees with source return')
    source_ret = match[2]
    depth = 0
    params = []
    start = match.end()
    for offset in range(start, len(ir)):
        char = ir[offset]
        if char == '(':
            depth += 1
        elif char == ')':
            if not depth:
                params.append(ir[start:offset].strip())
                break
            depth -= 1
        elif char == ',' and not depth:
            params.append(ir[start:offset].strip())
            start = offset + 1
    else:
        raise ValueError(f'{symbol}: unterminated source prototype')
    if params == ['']:
        params = []
    if len(params) != len(args):
        raise ValueError(f'{symbol}: BTF has {len(args)} arguments; '
                         f'lowered source has {len(params)}')
    body_start = ir.find('{', offset) + 1
    body_end = re.search(r'(?m)^}\s*$', ir[body_start:])
    if not body_start or not body_end:
        raise ValueError(f'{symbol}: source body missing')
    body = ir[body_start:body_start + body_end.start()]
    executable = '\n'.join(line for line in body.splitlines()
                           if '@llvm.dbg.' not in line)
    needed = set()
    nullable = set()
    for index, (param, arg) in enumerate(zip(params, args)):
        if '*' not in arg or index in address_args:
            continue
        if output_contract and index == output_contract[0]:
            continue
        name = re.search(r'%[\w.$-]+\s*$', param)
        if name is None or re.search(re.escape(name.group().strip()) + r'(?![\w.$-])',
                                     executable):
            needed.add(index)
            if index == identity_result_arg:
                nullable.add(index)
            if (name is not None and nullable_checked_pointers
                    and re.search(
                    r'\bicmp\s+(?:eq|ne)\s+ptr\s+(?:' +
                    re.escape(name.group().strip()) + r'\s*,\s*null|null\s*,\s*' +
                    re.escape(name.group().strip()) + r')\b', executable)):
                nullable.add(index)
    if copyin:
        needed.add(output_contract[0])
    if needed_pointer_args is not None:
        needed_pointer_args.update(needed)
    calling = match[1] or ''
    def llvm_type(value):
        if value == 'void':
            return 'void'
        if value == 'struct ebpfos_route_pair64':
            return '{ i64, i64 }'
        if '*' in value:
            return 'ptr'
        return 'i' + value[1:]
    btf_ret = llvm_type(ret)
    if source_ret != btf_ret and (source_ret, btf_ret) != ('i1', 'i8'):
        raise ValueError(f'{symbol}: BTF return {btf_ret} disagrees with '
                         f'source {source_ret}')
    source_types = []
    for index, (param, arg) in enumerate(zip(params, args)):
        source_type = re.match(r'(?:ptr|i\d+)\b', param)
        if not source_type:
            raise ValueError(f'{symbol}: source argument {index} has unsupported type')
        source_type = source_type[0]
        btf_type = llvm_type(arg)
        if source_type != btf_type and (source_type, btf_type) != ('i1', 'i8'):
            raise ValueError(f'{symbol}: BTF argument {index} {btf_type} '
                             f'disagrees with source {source_type}')
        source_types.append(source_type)
    decl = ', '.join(source_types)
    out = [
        '; Generated real-argument entry; the source body is linked separately.',
        'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"',
        'target triple = "bpf"',
        f'declare {calling}{source_ret} @{symbol}({decl})',
        'declare void @ebpfos_function_output(i64, i64)',
        *(['declare void @ebpfos_function_result_identity(i64, ptr)']
          if identity_result_arg is not None else
          ['declare void @ebpfos_function_result_ptr(i64, ptr)'] if '*' in ret else []),
        *(f'declare ptr @ebpfos_function_arg_{i}(i64)' for i in sorted(needed)
          if not copyin_words or i != output_contract[0]),
        *([f'declare ptr @ebpfos_function_arg_{output_contract[0]}_word{word}(i64)'
           for word in range(output_contract[1] // 8)] if copyin_words else []),
        *([f'declare void @ebpfos_function_writeback_{i}(i64, i64)'
           for i in range((output_contract[1] + 7) // 8)] if output_contract else
          [f'declare void @ebpfos_function_writeback_{i}(i64, i64)'
           for i in range(2)] if pair_result else []),
        'define i32 @ebpfos_function_entry(ptr %ctx) section "raw_tracepoint/ebpfos_function" {',
        'entry:',
        '  %tokenptr = getelementptr i64, ptr %ctx, i64 11',
        '  %token = load i64, ptr %tokenptr, align 8',
    ]
    if output_contract:
        index, size = output_contract[:2]
        buffer_type = f'i{size * 8}' if copyin and not copyin_words else f'[{size // 8} x i64]'
        out.append(f'  %outbuf = alloca {buffer_type}, align 8')
        if len(output_contract) == 3 and isinstance(output_contract[2], int):
            bound = output_contract[2]
            for scalar_index, arg in enumerate(args):
                if arg != 's64':
                    continue
                out += [
                    f'  %boundptr{scalar_index} = getelementptr i64, ptr %ctx, i64 {scalar_index}',
                    f'  %boundval{scalar_index} = load i64, ptr %boundptr{scalar_index}, align 8',
                    f'  %boundmin{scalar_index} = icmp sge i64 %boundval{scalar_index}, {-bound}',
                    f'  %boundmax{scalar_index} = icmp sle i64 %boundval{scalar_index}, {bound}',
                    f'  %within{scalar_index} = and i1 %boundmin{scalar_index}, %boundmax{scalar_index}',
                    f'  br i1 %within{scalar_index}, label %bound_ok{scalar_index}, label %fallback',
                    f'bound_ok{scalar_index}:',
                ]
        out += [
            f'  %outptr = getelementptr i64, ptr %ctx, i64 {index}',
            '  %outaddr = load i64, ptr %outptr, align 8',
            '  %outnonnull = icmp ne i64 %outaddr, 0',
            '  br i1 %outnonnull, label %out_ok, label %fallback',
            'out_ok:',
        ]
        if copyin_words:
            for word in range(size // 8):
                out += [
                    f'  %input{word} = call ptr @ebpfos_function_arg_{index}_word{word}(i64 %token)',
                    f'  %inputnonnull{word} = icmp ne ptr %input{word}, null',
                    f'  br i1 %inputnonnull{word}, label %input_ok{word}, label %fallback',
                    f'input_ok{word}:',
                    f'  %initial{word} = load i64, ptr %input{word}, align 8',
                    f'  %inputslot{word} = getelementptr [{size // 8} x i64], ptr %outbuf, i64 0, i64 {word}',
                    f'  store i64 %initial{word}, ptr %inputslot{word}, align 8',
                ]
        elif copyin:
            scalar_type = f'i{size * 8}'
            out += [
                f'  %input = call ptr @ebpfos_function_arg_{index}(i64 %token)',
                '  %inputnonnull = icmp ne ptr %input, null',
                '  br i1 %inputnonnull, label %input_ok, label %fallback',
                'input_ok:',
                f'  %initial = load {scalar_type}, ptr %input, align {size}',
                f'  store {scalar_type} %initial, ptr %outbuf, align {size}',
            ]
    def writeback():
        if not output_contract:
            return []
        if copyin and not copyin_words:
            scalar_type = f'i{output_contract[1] * 8}'
            lines = [f'  %outscalar = load {scalar_type}, ptr %outbuf, align {output_contract[1]}']
            if output_contract[1] == 8:
                value = '%outscalar'
            else:
                lines.append(f'  %outwide = zext {scalar_type} %outscalar to i64')
                value = '%outwide'
            lines.append(f'  call void @ebpfos_function_writeback_0(i64 %token, i64 {value})')
            return lines
        words = []
        for word in range(output_contract[1] // 8):
            words += [
                f'  %outwordptr{word} = getelementptr '
                f'[{output_contract[1] // 8} x i64], ptr %outbuf, i64 0, i64 {word}',
                f'  %outword{word} = load i64, ptr %outwordptr{word}, align 8',
                f'  call void @ebpfos_function_writeback_{word}'
                f'(i64 %token, i64 %outword{word})',
            ]
        return words
    values = []
    for index, arg in enumerate(args):
        if output_contract and index == output_contract[0]:
            value = '%outbuf'
        elif index in needed:
            out.append(f'  %a{index} = call ptr @ebpfos_function_arg_{index}(i64 %token)')
            if index in nullable:
                # A null native argument may reach the unchanged source's
                # null check. A failed lookup of a nonzero argument may not.
                out += [
                    f'  %rawptr{index} = getelementptr i64, ptr %ctx, i64 {index}',
                    f'  %rawarg{index} = load i64, ptr %rawptr{index}, align 8',
                    f'  %rawnull{index} = icmp eq i64 %rawarg{index}, 0',
                    f'  %lookupok{index} = icmp ne ptr %a{index}, null',
                    f'  %argvalid{index} = or i1 %rawnull{index}, %lookupok{index}',
                    f'  br i1 %argvalid{index}, label %arg_ok{index}, label %fallback',
                    f'arg_ok{index}:',
                ]
            else:
                out += [
                    f'  %nonnull{index} = icmp ne ptr %a{index}, null',
                    f'  br i1 %nonnull{index}, label %arg_ok{index}, label %fallback',
                    f'arg_ok{index}:',
                ]
            value = f'%a{index}'
        elif index in address_args:
            out += [
                f'  %p{index} = getelementptr i64, ptr %ctx, i64 {index}',
                f'  %v{index} = load i64, ptr %p{index}, align 8',
                f'  %a{index} = inttoptr i64 %v{index} to ptr',
            ]
            value = f'%a{index}'
        elif '*' in arg:
            value = 'null'
        elif (output_contract and len(output_contract) == 3 and
              isinstance(output_contract[2], int) and arg == 's64'):
            value = f'%boundval{index}'
        else:
            out += [
                f'  %p{index} = getelementptr i64, ptr %ctx, i64 {index}',
                f'  %v{index} = load i64, ptr %p{index}, align 8',
            ]
            value = f'%v{index}'
            if source_types[index] != 'i64':
                out.append(f'  %a{index} = trunc i64 {value} to {source_types[index]}')
                value = f'%a{index}'
        values.append(f'{source_types[index]} {value}')
    if ret == 'void':
        out.append(f'  call {calling}void @{symbol}({", ".join(values)})')
        out += writeback()
        if any('*' in arg for arg in args):
            out.append('  call void @ebpfos_function_output(i64 %token, i64 0)')
    else:
        out.append(f'  %result = call {calling}{source_ret} @{symbol}({", ".join(values)})')
        out += writeback()
        if pair_result:
            out += [
                '  %resultword0 = extractvalue { i64, i64 } %result, 0',
                '  %resultword1 = extractvalue { i64, i64 } %result, 1',
                '  call void @ebpfos_function_writeback_0(i64 %token, i64 %resultword0)',
                '  call void @ebpfos_function_writeback_1(i64 %token, i64 %resultword1)',
                '  call void @ebpfos_function_output(i64 %token, i64 0)',
            ]
        elif '*' in ret:
            if identity_result_arg is not None:
                out.append('  call void @ebpfos_function_result_identity'
                           '(i64 %token, ptr %result)')
            else:
                out.append('  call void @ebpfos_function_result_ptr(i64 %token, ptr %result)')
        elif source_ret != 'i64':
            extension = 'sext' if ret.startswith('s') else 'zext'
            out.append(f'  %return = {extension} {source_ret} %result to i64')
            value = '%return'
        else:
            value = '%result'
        if not pair_result and '*' not in ret:
            out.append(f'  call void @ebpfos_function_output(i64 %token, i64 {value})')
    out += ['  ret i32 0']
    if needed or output_contract:
        out += ['fallback:', '  ret i32 1']
    out += ['}', '']
    return '\n'.join(out)


def build_arg_helper(symbol, ret, args, needed_pointer_args=None,
                     output_contract=None, identity_result_arg=None,
                     pointer_refinements=None, field_contract=None,
                     shared_arg_kfuncs=None):
    pointer_refinements = pointer_refinements or {}
    pair_result = ret == 'struct ebpfos_route_pair64'
    copyin_words = bool(output_contract and len(output_contract) == 3 and
                        output_contract[2] == 'copyin_words')
    pointers = [(i, arg) for i, arg in enumerate(args)
                if '*' in arg and (needed_pointer_args is None or i in needed_pointer_args)
                and (not copyin_words or i != output_contract[0])]
    if not pointers and '*' not in ret and not output_contract and not field_contract and not pair_result:
        return None
    out = ['#include "vmlinux.h"']
    for index, arg in pointers:
        arg = pointer_refinements.get(str(index), arg)
        name = arg_kfunc(symbol, index)
        if shared_arg_kfuncs is not None:
            name = shared_arg_kfuncs[name]
        out += [
            f'extern {arg} {name}(u64 token) __attribute__((section(".ksyms")));',
            f'{arg} ebpfos_function_arg_{index}(u64 token)',
            '{',
            f'  return {name}(token);',
            '}',
        ]
    if copyin_words:
        index = output_contract[0]
        arg = args[index]
        for word in range(output_contract[1] // 8):
            name = arg_word_kfunc(symbol, index, word)
            out += [
                f'extern {arg} {name}(u64 token) __attribute__((section(".ksyms")));',
                f'{arg} ebpfos_function_arg_{index}_word{word}(u64 token)',
                '{',
                f'  return {name}(token);',
                '}',
            ]
    if identity_result_arg is not None:
        name = result_kfunc(symbol)
        out += [
            f'extern void {name}(u64 token, const void *value__ign) '
            '__attribute__((section(".ksyms")));',
            'void ebpfos_function_result_identity(u64 token, const void *value)',
            '{',
            f'  {name}(token, value);',
            '}',
        ]
    elif '*' in ret:
        name = result_kfunc(symbol)
        out += [
            f'extern void {name}(u64 token, {ret} value__nullable) '
            '__attribute__((section(".ksyms")));',
            f'void ebpfos_function_result_ptr(u64 token, {ret} value)',
            '{',
            f'  {name}(token, value);',
            '}',
        ]
    if output_contract or pair_result:
        for word in range(2 if pair_result else (output_contract[1] + 7) // 8):
            name = writeback_kfunc(symbol, word)
            out += [
                f'extern void {name}(u64 token, u64 value) '
                '__attribute__((section(".ksyms")));',
                f'void ebpfos_function_writeback_{word}(u64 token, u64 value)',
                '{',
                f'  {name}(token, value);',
                '}',
            ]
    if field_contract:
        name = field_kfunc(symbol)
        out += [
            f'extern void {name}(u64 value) __attribute__((section(".ksyms")));',
            'void ebpfos_function_field_writeback(u64 value)',
            '{',
            f'  {name}(value);',
            '}',
        ]
    return '\n'.join(out) + '\n'


def run(*cmd):
    subprocess.run(cmd, check=True)


def checkpoint_entry(linked, plugin, symbol, output):
    """Lower a direct root after argument binding, before source inlining."""
    subprocess.run(
        ['opt', '-load-pass-plugin=' + str(plugin.resolve()),
         '-passes=p-loop-steps,verify', str(linked), '-o', str(output)],
        check=True, env={**os.environ, 'P_LOOP_ROOT': symbol})
    return output


def export_source_body(ir, symbol):
    # The split unit may retain the selected source body as local linkage.
    # Its entry lives in a second module, so make this one definition linkable.
    escaped = re.escape(symbol)
    pattern = rf'(?m)^(define )(?:(internal|private) )(?=[^\n]*@{escaped}\()'
    exported, count = re.subn(pattern, r'\1dso_local ', ir, count=1)
    return exported if count else ir


def inline_source(ir, symbol):
    """Inline source calls whose ABI exceeds BPF subcall registers."""
    escaped = re.escape(symbol)
    pattern = rf'(?m)^define[^\n]*@{escaped}\([^\n]*\)[^\n]*'
    def mark_inline(match):
        header = match[0]
        start = header.index(f'@{symbol}(') + len(symbol) + 2
        depth = 1
        for close in range(start, len(header)):
            depth += (header[close] == '(') - (header[close] == ')')
            if depth == 0:
                break
        else:
            raise ValueError(f'{symbol}: unterminated source prototype')
        prefix, suffix = header[:close + 1], header[close + 1:]
        marker = re.search(r'\s+(?:#\d+|section\b|align\b|!dbg\b|\{)', suffix)
        position = marker.start() if marker else len(suffix)
        return prefix + suffix[:position] + ' alwaysinline' + suffix[position:]
    inlined, count = re.subn(pattern, mark_inline, ir, count=1)
    if count != 1:
        raise ValueError(f'{symbol}: source definition missing for inline')
    return inlined


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--manifest', type=Path,
                        help='BTF signatures saved when the matching stubs were generated')
    parser.add_argument('--abi', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--nullable-checked-pointers', action='store_true', default=True,
                        help='pass null for pointer arguments checked by the source; '
                             'the stock verifier must still admit the result')
    parser.add_argument('--output-contracts', type=Path,
                        help='write-only output contracts from output_contract.py')
    parser.add_argument('--identity-contracts', type=Path,
                        help='pointer identity results from identity_contract.py')
    parser.add_argument('--pointer-refinements', type=Path,
                        help='source-checked void pointer BTF types')
    parser.add_argument('--field-contracts', type=Path,
                        help='source-checked scalar struct field writebacks')
    parser.add_argument('--shared-arg-kfuncs', type=Path,
                        help='typed route accessor names shared by type and slot')
    parser.add_argument('--abi-plugin', type=Path,
                        help='compiler ABI pass plugin for constant-table lowering')
    parser.add_argument('--lower-wide-arithmetic', action='store_true',
                        help='run the generic wide multiply comparison and shift '
                             'passes used by the per-function census')
    parser.add_argument('--indirect-plugin', type=Path,
                        help='lower cut-mode typed native imports before BPF codegen')
    parser.add_argument('--native-addresses', type=Path,
                        help='matching-image native addresses for cut-mode imports')
    parser.add_argument('--machine-plugin', type=Path,
                        help='generic x86 machine-import pass for source inline assembly')
    parser.add_argument('--section-plugin', type=Path,
                        help='section-convention pass before machine-import lowering')
    parser.add_argument('--section-features', type=Path,
                        help='measured guest CPU features for boot-patched alternatives')
    parser.add_argument('--x86-plugin', type=Path,
                        help='P x86 lowering after section and machine passes')
    parser.add_argument('--loop-plugin', type=Path,
                        help='checkpoint scalar retry roots for same-CPU L1 re-entry; '
                             'requires an image with the function-step services')
    parser.add_argument('--address-plugin', type=Path,
                        help='identify address-only pointer arguments with LLVM use analysis')
    parser.add_argument('symbol')
    args = parser.parse_args()
    if bool(args.indirect_plugin) != bool(args.native_addresses):
        parser.error('--indirect-plugin and --native-addresses are required together')
    if args.lower_wide_arithmetic and not args.abi_plugin:
        parser.error('--lower-wide-arithmetic requires --abi-plugin')
    if args.section_features and not args.section_plugin:
        parser.error('--section-features requires --section-plugin')
    btf = parse_btf(subprocess.check_output(
        [str(args.bpftool), 'btf', 'dump', 'file', str(args.vmlinux),
         'format', 'raw'], text=True))
    if args.manifest:
        ret, params = json.loads(args.manifest.read_text())[args.symbol]
    else:
        ret, params = signature(btf, args.symbol)
    work = args.output.parent
    source_abi = args.abi
    if args.section_plugin:
        source_abi = work / 'function-sections.bc'
        env = dict(os.environ)
        env.pop('U_SECTION_EARLY', None)
        if args.section_features:
            env['U_SECTION_FEATURES'] = str(args.section_features.resolve())
        subprocess.run(
            ['opt', '-load-pass-plugin=' + str(args.section_plugin.resolve()),
             '-passes=u-section-conventions,verify', str(args.abi),
             '-o', str(source_abi)], check=True, env=env)
    if args.machine_plugin:
        machine_input = source_abi
        source_abi = work / 'function-machine.bc'
        run('opt', '-load-pass-plugin=' + str(args.machine_plugin.resolve()),
            '-passes=u-machine-imports,verify', str(machine_input), '-o', str(source_abi))
    if args.x86_plugin:
        x86_input = source_abi
        source_abi = work / 'function-x86.bc'
        run('opt', '-load-pass-plugin=' + str(args.x86_plugin.resolve()),
            '-passes=p-x86-lower,p-x86-aggregate-imports,verify',
            str(x86_input), '-o', str(source_abi))
    ir = subprocess.check_output(['llvm-dis', '-o', '-', str(source_abi)], text=True)
    address_args = ()
    if args.address_plugin:
        report = subprocess.check_output(
            ['opt', '-load-pass-plugin=' + str(args.address_plugin.resolve()),
             '-passes=ebpfos-route-address-arguments', '-disable-output',
             str(source_abi)], text=True)
        (work / 'address-arguments.json').write_text(report)
        address_args = json.loads(report).get(args.symbol, ())
    entry = work / 'function-entry.ll'
    helper = work / 'function-output.bc'
    arg_helper = work / 'function-args.bc'
    source = work / 'function-source.bc'
    linked = work / 'function-linked.bc'
    trimmed = work / 'function-trimmed.bc'
    needed_pointer_args = set()
    contracts = json.loads(args.output_contracts.read_text()) if args.output_contracts else {}
    output_contract = contracts.get(args.symbol)
    identities = json.loads(args.identity_contracts.read_text()) if args.identity_contracts else {}
    identity_result_arg = identities.get(args.symbol)
    refinements = json.loads(args.pointer_refinements.read_text()) if args.pointer_refinements else {}
    pointer_refinements = refinements.get(args.symbol, {})
    fields = json.loads(args.field_contracts.read_text()) if args.field_contracts else {}
    field_contract = fields.get(args.symbol)
    if args.loop_plugin and (ret not in ('void', 's8', 'u8', 's16', 'u16',
                                        's32', 'u32', 's64', 'u64') or
                             output_contract or field_contract):
        raise ValueError(f'{args.symbol}: loop steps require a scalar or void '
                         'root with direct in-place arguments; staged output '
                         'storage cannot survive provider re-entry')
    shared_arg_kfuncs = (json.loads(args.shared_arg_kfuncs.read_text())
                         if args.shared_arg_kfuncs else None)
    tagged = tagged_pointer_args(btf, args.symbol)
    if ((output_contract and output_contract[0] in tagged) or
            (field_contract and field_contract[0] in tagged) or
            any(int(index) in tagged for index in pointer_refinements)):
        raise ValueError(f'{args.symbol}: tagged pointer cannot use a typed access contract')
    if field_contract:
        if infer_field_contract(ir, args.symbol, btf) != field_contract:
            raise ValueError(f'{args.symbol}: field contract disagrees with source or BTF')
    entry.write_text(build_entry(ir, args.symbol, ret, params, needed_pointer_args,
                                 args.nullable_checked_pointers, output_contract,
                                 identity_result_arg, address_args))
    source_ir = work / 'function-source.ll'
    source_body = export_source_body(
        stage_store(ir, args.symbol, field_contract) if field_contract else ir,
        args.symbol)
    inline = (bool(args.loop_plugin) or ret == 'struct ebpfos_route_pair64'
              or len(params) > 5)
    if inline:
        source_body = inline_source(source_body, args.symbol)
    source_ir.write_text(source_body)
    run('llvm-as', str(source_ir), '-o', str(source))
    run('clang', '-target', 'bpf', '-O2', '-g', '-fshort-wchar',
        '-emit-llvm', '-c', str(Path(__file__).with_name('output.c')),
        '-o', str(helper))
    inputs = [source, entry, helper]
    if not re.search(r'(?m)^@[^\n]*section "license"', ir):
        license_source = work / 'function-license.c'
        license_bitcode = work / 'function-license.bc'
        license_source.write_text(
            'char ebpfos_function_license[] '
            '__attribute__((section("license"), used)) = "GPL";\n')
        run('clang', '-target', 'bpf', '-O2', '-fshort-wchar', '-emit-llvm', '-c',
            str(license_source), '-o', str(license_bitcode))
        inputs.append(license_bitcode)
    if (arg_source := build_arg_helper(args.symbol, ret, params, needed_pointer_args,
                                      output_contract, identity_result_arg,
                                      pointer_refinements, field_contract,
                                      shared_arg_kfuncs)):
        arg_c = work / 'function-args.c'
        btf_header = work / 'vmlinux.h'
        btf_header.write_text(subprocess.check_output(
            [str(args.bpftool), 'btf', 'dump', 'file', str(args.vmlinux),
             'format', 'c'], text=True))
        arg_c.write_text(arg_source)
        run('clang', '-target', 'bpf', '-O2', '-g', '-fshort-wchar',
            '-emit-llvm', '-c', str(arg_c), '-o', str(arg_helper))
        inputs.append(arg_helper)
    run('llvm-link', *(str(path) for path in inputs), '-o', str(linked))
    if args.indirect_plugin:
        lowered = work / 'function-imports.bc'
        subprocess.run(
            ['opt', '-mtriple=bpf',
             '-load-pass-plugin=' + str(args.indirect_plugin.resolve()),
             '-passes=ebpfos-indirect-dispatch,verify', str(linked),
             '-o', str(lowered)], check=True,
            env={**os.environ,
                 'EBPFOS_NATIVE_ADDRESSES': str(args.native_addresses.resolve())})
        linked = lowered
    if args.abi_plugin:
        lowered = work / 'function-lowered.bc'
        passes = ('ebpfos-pack-defined-return,ebpfos-pack-defined-abi,'
                  if args.indirect_plugin else '')
        if args.lower_wide_arithmetic:
            passes += 'ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,'
        passes += 'ebpfos-lower-const-tables,verify'
        run('opt', '-load-pass-plugin=' + str(args.abi_plugin.resolve()),
            '-passes=' + passes, str(linked),
            '-o', str(lowered))
        linked = lowered
    if args.loop_plugin:
        linked = checkpoint_entry(linked, args.loop_plugin, args.symbol,
                                  work / 'function-steps.bc')
    passes = ('always-inline,' if inline else '') + \
             'internalize,globaldce,verify'
    public_api = ('ebpfos_function_entry,f_probe_license,p_entry_root,'
                  'ebpfos_component_arena')
    if args.indirect_plugin:
        public_api += ',i_native_calls'
    run('opt', '-passes=' + passes,
        '-internalize-public-api-list=' + public_api,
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
