#!/usr/bin/env python3
"""Defined cell addresses through chained GEPs and dense scalar records."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(name, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (name + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(name=name, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode(); return r.stdout

    ir = '''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
%pair = type { i32, i32 }
'''
    values = [(i * 1009 + 17) & 65535 for i in range(35)]
    rows = ', '.join('[7 x i16] [' + ', '.join(f'i16 {v}' for v in values[i:i+7]) + ']'
                     for i in range(0, 35, 7))
    ir += f'@rows = internal constant [5 x [7 x i16]] [{rows}]\n'
    flags = [(i * 13 + 7) & 255 for i in range(256)]
    ir += '@flags = internal constant [256 x i8] [' + ', '.join(f'i8 {v}' for v in flags) + ']\n'
    ir += '''define i8 @unsized_view(i64 %i) {
 %p = getelementptr [0 x i8], ptr @flags, i64 0, i64 %i
 %v = load i8, ptr %p
 ret i8 %v
}
define zeroext i1 @masked_predicate(i64 %i) {
 %p = getelementptr [0 x i8], ptr @flags, i64 0, i64 %i
 %v = load i8, ptr %p
 %mask = and i8 %v, 68
 %answer = icmp ne i8 %mask, 0
 ret i1 %answer
}
'''
    for name, args, address in [
        ('chain', 'i64 %row, i64 %col', ' %r = getelementptr [5 x [7 x i16]], ptr @rows, i64 0, i64 %row\n %p = getelementptr i16, ptr %r, i64 %col'),
        ('narrow', 'i16 %row, i32 %col', ' %r = getelementptr [5 x [7 x i16]], ptr @rows, i64 0, i16 %row\n %p = getelementptr i16, ptr %r, i32 %col'),
        ('negative', 'i64 %row, i64 %col', ' %r = getelementptr [5 x [7 x i16]], ptr @rows, i64 1, i64 %row\n %q = getelementptr i16, ptr %r, i64 -35\n %p = getelementptr i16, ptr %q, i64 %col'),
        ('previous', 'i64 %row, i64 %col', ' %r = getelementptr [5 x [7 x i16]], ptr @rows, i64 0, i64 %row\n %q = getelementptr i16, ptr %r, i64 -1\n %p = getelementptr i16, ptr %q, i64 %col'),
    ]:
        ir += f'''define i64 @{name}({args}) {{
{address}
 %v = load i16, ptr %p
 %result = zext i16 %v to i64
 ret i64 %result
}}
'''
    records = ', '.join(f'%pair {{ i32 {i*17+3}, i32 {i*31+7} }}' for i in range(16))
    ir += f'''@records = internal constant [16 x %pair] [{records}]
define i64 @record(i64 %row, i64 %field) {{
 %r = getelementptr [16 x %pair], ptr @records, i64 0, i64 %row
 %p = getelementptr i32, ptr %r, i64 %field
 %v = load i32, ptr %p
 %result = zext i32 %v to i64
 ret i64 %result
}}
define i64 @field(i64 %row) {{
 %r = getelementptr [16 x %pair], ptr @records, i64 0, i64 %row
 %p = getelementptr %pair, ptr %r, i64 0, i32 1
 %v = load i32, ptr %p
 %result = zext i32 %v to i64
 ret i64 %result
}}
'''
    exclusions = {
        'padded': ('[2 x { i8, i32 }]', 'i32', 'i64 0, i64 %i, i32 1', ''),
        'mixed': ('[2 x { i32, ptr }]', 'i32', 'i64 0, i64 %i, i32 0', ''),
        'partial': ('[4 x i64]', 'i32', 'i64 0, i64 %i', ''),
        'capacity': ('[17 x { i64, i64 }]', 'i64', 'i64 0, i64 %i, i32 1', ''),
        'volatile': ('[16 x %pair]', 'i32', 'i64 0, i64 %i, i32 1', 'volatile '),
        'atomic': ('[16 x %pair]', 'i32', 'i64 0, i64 %i, i32 1', 'atomic '),
    }
    for name, (ty, scalar, indices, kind) in exclusions.items():
        suffix = ' monotonic, align 4' if kind == 'atomic ' else ''
        ir += f'''@keep_{name} = internal constant {ty} zeroinitializer
define {scalar} @keep_{name}_read(i64 %i) {{
 %p = getelementptr {ty}, ptr @keep_{name}, {indices}
 %v = load {kind}{scalar}, ptr %p{suffix}
 ret {scalar} %v
}}
'''
    ir += '''define i32 @keep_unaligned(i64 %i) {
 %p = getelementptr i8, ptr @records, i64 %i
 %v = load i32, ptr %p, align 1
 ret i32 %v
}
define i32 @keep_unaligned_constant(i64 %i) {
 %r = getelementptr [16 x %pair], ptr @records, i64 0, i64 %i
 %p = getelementptr i8, ptr %r, i64 1
 %v = load i32, ptr %p, align 1
 ret i32 %v
}
'''
    (a.out / 'source.ll').write_text(ir)
    run('assemble', ['llvm-as-18', a.out / 'source.ll', '-o', a.out / 'source.bc'])
    lower = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()), '-passes=ebpfos-constant-table-loads,verify']
    counts = json.loads(run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'fixed.bc']))
    assert counts == dict(pointer_table_loads=0, integer_table_loads=11, finite_global_reads=0, constant_byte_copies=0, functions=11), counts
    after = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    for name in ['unsized_view', 'masked_predicate']:
        body = after.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
        assert 'load ' not in body and 'table.word.mask' in body
        assert 'icmp ' not in body and 'select ' not in body
    for name in ['chain', 'narrow', 'negative', 'previous', 'record', 'field']:
        assert 'load ' not in after.split('@' + name + '(', 1)[1].split('\n}', 1)[0], name
    for name in ['padded', 'mixed', 'capacity']:
        assert 'load ' not in after.split('@keep_' + name + '_read(', 1)[1].split('\n}', 1)[0], name
    for name in ['partial', 'volatile', 'atomic']:
        assert 'load ' in after.split('@keep_' + name + '_read(', 1)[1].split('\n}', 1)[0], name
    assert 'load ' in after.split('@keep_unaligned(', 1)[1].split('\n}', 1)[0]
    assert 'load ' in after.split('@keep_unaligned_constant(', 1)[1].split('\n}', 1)[0]
    repeat = json.loads(run('repeat', [*lower, a.out / 'fixed.bc', '-o', a.out / 'twice.bc']))
    assert not any(repeat.values())
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    libs = []
    for name in ['source', 'fixed']:
        run(name + '-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic', '-filetype=obj', a.out / (name + '.bc'), '-o', a.out / (name + '.o')])
        run(name + '-library', ['clang-18', '-shared', a.out / (name + '.o'), '-o', a.out / (name + '.so')])
        libs.append(ctypes.CDLL(str((a.out / (name + '.so')).resolve())))
    cases = 0
    for i, value in enumerate(flags):
        for lib in libs:
            lib.unsized_view.argtypes, lib.unsized_view.restype = [ctypes.c_uint64], ctypes.c_uint8
            lib.masked_predicate.argtypes, lib.masked_predicate.restype = [ctypes.c_uint64], ctypes.c_bool
            assert lib.unsized_view(i) == value
            assert lib.masked_predicate(i) == bool(value & 68)
        cases += 2
    for name in ['chain', 'negative', 'previous', 'narrow']:
        for row in [-3, -1, 0, 1, 5, 9] + ([1 << 63, -(1 << 63)] if name != 'narrow' else []):
            for cell, value in enumerate(values):
                col = cell - row*7 + (name == 'previous')
                for lib in libs:
                    f = getattr(lib, name); f.restype = ctypes.c_uint64
                    f.argtypes = [ctypes.c_int16, ctypes.c_int32] if name == 'narrow' else [ctypes.c_int64]*2
                    assert f(row, col) == value, (name, row, col)
                cases += 1
    cells = [v for i in range(16) for v in [i*17+3, i*31+7]]
    for row in [-3, -1, 0, 1, 16, 1 << 61, -(1 << 61)]:
        for cell, value in enumerate(cells):
            for lib in libs:
                lib.record.argtypes, lib.record.restype = [ctypes.c_int64]*2, ctypes.c_uint64
                assert lib.record(row, cell-row*2) == value
            cases += 1
    for row in range(16):
        for lib in libs:
            lib.field.argtypes, lib.field.restype = [ctypes.c_int64], ctypes.c_uint64
            assert lib.field(row) == row*31+7
        cases += 1
    run('native', ['opt-18', '-mtriple=x86_64-pc-linux-gnu', a.out / 'source.bc', '-o', a.out / 'native.bc'])
    run('native-after', [*lower, a.out / 'native.bc', '-o', a.out / 'native-after.bc'])
    assert (a.out / 'native.bc').read_bytes() == (a.out / 'native-after.bc').read_bytes()
    summary = dict(host_pairs=cases, folded_loads=counts['integer_table_loads'], exclusions=5, modular_addresses=True,
                   scalar_limit_words=32, predicate_projection=True, scalar_word_masks=True, native_unchanged=True, idempotent=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
