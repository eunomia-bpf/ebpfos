#!/usr/bin/env python3
"""Exact immutable fields, padded records, and a wrapped cross-field address."""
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

    def run(label, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=argv, returncode=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode(); return r.stdout

    widths = [8, 16, 32, 64]
    padded = [[(i * 1009 + j * 123 + 7) & ((1 << bits) - 1)
               for j, bits in enumerate(widths)] for i in range(4)]
    mixed = [[i * 17 + 3, i * 31 + 7, i * 101 + 11] for i in range(4)]
    ir = '''target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
target triple = "bpf"
%padded = type { i8, i16, i32, i64 }
%mixed = type { ptr, i32, i8, i32 }
'''
    ir += '@padded = internal constant [4 x %padded] [' + ', '.join(
        '%padded { ' + ', '.join(f'i{bits} {row[j]}' for j, bits in enumerate(widths)) + ' }'
        for row in padded) + ']\n'
    ir += '@mixed = internal constant [4 x %mixed] [' + ', '.join(
        f'%mixed {{ ptr null, i32 {row[0]}, i8 {row[1]}, i32 {row[2]} }}'
        for row in mixed) + ']\n'
    for field, bits in enumerate(widths):
        suffix = '' if field == 0 else f', i32 {field}'
        conversion = f'%r = zext i{bits} %v to i64' if bits < 64 else '%r = add i64 %v, 0'
        ir += f'''define i64 @field{bits}(i64 %i) {{
  %p = getelementptr [4 x %padded], ptr @padded, i64 0, i64 %i{suffix}
  %v = load i{bits}, ptr %p
  {conversion}
  ret i64 %r
}}
'''
    for field, bits in enumerate([32, 8, 32], 1):
        ir += f'''define i64 @mixed{field}(i32 %i) {{
  %index = zext i32 %i to i64
  %p = getelementptr [4 x %mixed], ptr @mixed, i64 0, i64 %index, i32 {field}
  %v = load i{bits}, ptr %p
  %r = zext i{bits} %v to i64
  ret i64 %r
}}
'''
    ir += '''define i32 @wide24(i64 %i) {
  %p = getelementptr [4 x %mixed], ptr @mixed, i64 0, i64 %i, i32 1
  %v = load i32, ptr %p
  ret i32 %v
}
define ptr @pointer(i32 %i) {
  %index = zext i32 %i to i64
  %p = getelementptr [4 x %mixed], ptr @mixed, i64 0, i64 %index, i32 0
  %v = load ptr, ptr %p
  ret ptr %v
}
define i16 @partial(i64 %i) {
  %p = getelementptr [4 x %padded], ptr @padded, i64 0, i64 %i, i32 2
  %v = load i16, ptr %p
  ret i16 %v
}
'''
    for name, operation in [('volatile', 'load volatile'), ('atomic', 'load atomic')]:
        suffix = ' monotonic, align 8' if name == 'atomic' else ''
        ir += f'''define i64 @{name}(i64 %i) {{
  %p = getelementptr [4 x %padded], ptr @padded, i64 0, i64 %i, i32 3
  %v = {operation} i64, ptr %p{suffix}
  ret i64 %v
}}
'''
    (a.out / 'source.ll').write_text(ir)
    run('assemble', ['llvm-as-18', a.out / 'source.ll', '-o', a.out / 'source.bc'])
    opt = ['opt-18', '-load-pass-plugin', a.plugin.resolve(), '-passes=ebpfos-constant-table-loads,verify']
    stats = json.loads(run('lower', [*opt, a.out / 'source.bc', '-o', a.out / 'fixed.bc']))
    assert stats == dict(integer_table_loads=7, pointer_table_loads=1, finite_global_reads=0, constant_byte_copies=0, functions=8), stats
    after = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    for name in ['wide24', 'partial', 'volatile', 'atomic']:
        assert 'load ' in after.split('@' + name + '(', 1)[1].split('\n}', 1)[0], name
    assert not any(json.loads(run('repeat', [*opt, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])).values())
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    run('native-input', ['opt-18', '-mtriple=x86_64-pc-linux-gnu', a.out / 'source.bc', '-o', a.out / 'native.bc'])
    run('native-lower', [*opt, a.out / 'native.bc', '-o', a.out / 'native-fixed.bc'])
    native = run('native-ir', ['llvm-dis-18', a.out / 'native.bc', '-o', '-'])
    native_fixed = run('native-fixed-ir', ['llvm-dis-18', a.out / 'native-fixed.bc', '-o', '-'])
    assert native.splitlines()[1:] == native_fixed.splitlines()[1:]
    libs = []
    for label in ['source', 'fixed']:
        run(label + '-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic', '-filetype=obj', a.out / (label + '.bc'), '-o', a.out / (label + '.o')])
        run(label + '-library', ['clang-18', '-shared', a.out / (label + '.o'), '-o', a.out / (label + '.so')])
        libs.append(ctypes.CDLL(str((a.out / (label + '.so')).resolve())))
    cases = 0
    for j, bits in enumerate(widths):
        for base in [0, 1 << 60, -(1 << 60)]:
            for i in range(4):
                for lib in libs:
                    fn = getattr(lib, 'field' + str(bits)); fn.argtypes, fn.restype = [ctypes.c_int64], ctypes.c_uint64
                    assert fn(base + i) == padded[i][j]
                cases += 1
    for field in range(1, 4):
        for i in range(4):
            for lib in libs:
                fn = getattr(lib, 'mixed' + str(field)); fn.argtypes, fn.restype = [ctypes.c_uint32], ctypes.c_uint64
                assert fn(i) == mixed[i][field - 1]
            cases += 1
    for lib in libs:
        lib.wide24.argtypes, lib.wide24.restype = [ctypes.c_uint64], ctypes.c_uint32
        assert lib.wide24(((1 << 64) + 8) // 24) == mixed[0][2]
    cases += 1
    summary = dict(host_paired_cases=cases, differences=0, field_widths=widths,
                   record_strides=[16, 24], exclusions=4, wrapped_cross_field_case=True)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n'); print(json.dumps(summary))


if __name__ == '__main__': main()
