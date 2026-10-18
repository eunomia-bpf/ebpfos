#!/usr/bin/env python3
"""Nested immutable lookup semantics, including valid modular addresses."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout

    ir = '''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
@a = internal global i64 11
@b = internal global i64 99
@rows = internal constant [2 x [3 x ptr]] [[3 x ptr] [ptr @a, ptr null, ptr @b], [3 x ptr] [ptr @b, ptr @a, ptr null]]
@indices = internal constant [3 x i64] [i64 0, i64 1, i64 0]
'''
    for name, args, address, prefix in [
        ('lookup', 'i64 %row, i64 %col', 'i64 %row, i64 %col', ''),
        ('first', 'i64 %row', 'i64 %row', ''),
        ('narrow', 'i32 %row, i16 %col', 'i32 %row, i16 %col', ''),
        ('dependent', 'i64 %input', 'i64 %row, i64 2',
         ' %ip = getelementptr [3 x i64], ptr @indices, i64 0, i64 %input\n %row = load i64, ptr %ip\n'),
    ]:
        ir += f'''define i64 @{name}({args}) {{
{prefix} %p = getelementptr [2 x [3 x ptr]], ptr @rows, i64 0, {address}
 %v = load ptr, ptr %p
 %null = icmp eq ptr %v, null
 br i1 %null, label %missing, label %read
read:
 %answer = load i64, ptr %v
 ret i64 %answer
missing:
 ret i64 0
}}
'''
    values = [(i * 1009) & 65535 for i in range(100)]
    rows = ', '.join('[20 x i16] [' + ', '.join(f'i16 {v}' for v in values[i:i+20]) + ']'
                     for i in range(0, 100, 20))
    ir += f'''@integers = internal constant [5 x [20 x i16]] [{rows}]
define i64 @integer(i64 %row, i64 %col) {{
 %p = getelementptr [5 x [20 x i16]], ptr @integers, i64 0, i64 %row, i64 %col
 %v = load i16, ptr %p
 %result = zext i16 %v to i64
 ret i64 %result
}}
'''
    excluded = ['mutable', 'weak', 'late', 'capacity', 'scalar_capacity', 'volatile', 'atomic', 'mismatched', 'function']
    for name in excluded:
        ty = '[2 x [3 x ptr]]'
        attributes, initialization, operation = 'internal constant', 'zeroinitializer', 'load ptr'
        if name == 'mutable': attributes = 'internal global'
        if name == 'weak': attributes = 'weak constant'
        if name == 'late': attributes = 'internal externally_initialized constant'
        if name == 'capacity': ty = '[3 x [43 x ptr]]'
        if name == 'scalar_capacity': ty, operation = '[2 x [17 x i64]]', 'load i64'
        if name == 'volatile': operation = 'load volatile ptr'
        if name == 'atomic': operation = 'load atomic ptr'
        if name == 'mismatched': operation = 'load i32'
        if name == 'function':
            initialization = '[[3 x ptr] [ptr @lookup, ptr null, ptr null], [3 x ptr] zeroinitializer]'
        ir += f'@keep_{name} = {attributes} {ty} {initialization}\n'
        result = 'i64' if name == 'scalar_capacity' else 'i32' if name == 'mismatched' else 'ptr'
        suffix = ' monotonic, align 8' if name == 'atomic' else ''
        ir += f'''define {result} @keep_{name}_read(i64 %row, i64 %col) {{
 %p = getelementptr {ty}, ptr @keep_{name}, i64 0, i64 %row, i64 %col
 %v = {operation}, ptr %p{suffix}
 ret {result} %v
}}
'''
    (a.out / 'source.ll').write_text(ir)
    run('assemble', ['llvm-as-18', a.out / 'source.ll', '-o', a.out / 'source.bc'])
    lower = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-constant-table-loads,verify']
    counts = json.loads(run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'fixed.bc']))
    assert counts == dict(pointer_table_loads=4, integer_table_loads=2, finite_global_reads=0, constant_byte_copies=0, functions=5), counts
    after = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    for name in ['lookup', 'first', 'narrow', 'dependent']:
        body = after.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
        assert 'load ptr' not in body and 'phi ptr' in body
    for name in excluded:
        assert 'load ' in after.split('@keep_' + name + '_read(', 1)[1].split('\n}', 1)[0], name
    assert 'ptrtoint' not in after and 'inttoptr' not in after
    counts = json.loads(run('repeat', [*lower, a.out / 'fixed.bc', '-o', a.out / 'twice.bc']))
    assert counts == dict(pointer_table_loads=0, integer_table_loads=0, finite_global_reads=0, constant_byte_copies=0, functions=0)
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    libraries = []
    for name in ['source', 'fixed']:
        run(name + '-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic',
                              '-filetype=obj', a.out / (name + '.bc'), '-o', a.out / (name + '.o')])
        run(name + '-library', ['clang-18', '-shared', a.out / (name + '.o'), '-o', a.out / (name + '.so')])
        libraries.append(ctypes.CDLL(str((a.out / (name + '.so')).resolve())))
    cases = 0
    expected = [11, 0, 99, 99, 11, 0]
    # A non-inbounds GEP may cross a row, or wrap its full-width byte offset.
    # Execute only addresses that name cells in this actual allocation.
    for row in [-3, -1, 0, 1, 2, 5, 1 << 61, -(1 << 61)]:
        for index, value in enumerate(expected):
            col = index - 3 * row
            for library in libraries:
                library.lookup.argtypes, library.lookup.restype = [ctypes.c_int64, ctypes.c_int64], ctypes.c_uint64
                assert library.lookup(row, col) == value, (row, col, value)
            cases += 1
    for row in [-1, 0, 1, 2]:
        for col in range(-6, 9):
            index = row*3+col
            if not 0 <= index < 6: continue
            for library in libraries:
                library.narrow.argtypes, library.narrow.restype = [ctypes.c_int32, ctypes.c_int16], ctypes.c_uint64
                assert library.narrow(row, col) == expected[index]
            cases += 1
    for row in [0, 1, 1 << 61, (1 << 61) + 1, -(1 << 61), -(1 << 61) + 1]:
        for library in libraries:
            library.first.argtypes, library.first.restype = [ctypes.c_int64], ctypes.c_uint64
            assert library.first(row) == (11 if row % 2 == 0 else 99)
        cases += 1
    for index, value in enumerate([99, 0, 99]):
        for library in libraries:
            library.dependent.argtypes, library.dependent.restype = [ctypes.c_int64], ctypes.c_uint64
            assert library.dependent(index) == value
        cases += 1
    for index, value in enumerate(values):
        for library in libraries:
            library.integer.argtypes, library.integer.restype = [ctypes.c_int64, ctypes.c_int64], ctypes.c_uint64
            assert library.integer(index // 20, index % 20) == value
        cases += 1
    run('native', ['opt-18', '-mtriple=x86_64-pc-linux-gnu', a.out / 'source.bc', '-o', a.out / 'native.bc'])
    run('native-unchanged', [*lower, a.out / 'native.bc', '-o', a.out / 'native-fixed.bc'])
    native = run('native-ir', ['llvm-dis-18', a.out / 'native.bc', '-o', '-'])
    native_after = run('native-fixed-ir', ['llvm-dis-18', a.out / 'native-fixed.bc', '-o', '-'])
    assert native.splitlines()[1:] == native_after.splitlines()[1:]
    (a.out / 'summary.json').write_text(json.dumps(dict(host_pairs=cases, nested_pointer_loads=4,
        nested_integer_loads=1, chained_lookup_indices_retained=True, modular_and_cross_row_addresses=True,
        implicit_trailing_zero=True, narrow_signed_indices=True, exclusions=len(excluded),
        native_unchanged=True, idempotent=True, stock_admission_claim=False), indent=2) + '\n')


if __name__ == '__main__':
    main()
