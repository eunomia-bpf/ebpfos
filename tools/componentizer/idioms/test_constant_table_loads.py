#!/usr/bin/env python3
"""Immutable data references survive lookup; actual object extents constrain folding."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess

IR = '''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
@ints = internal constant [3 x i64] [i64 11, i64 97, i64 -3]
@a = internal constant i64 12
@b = internal constant i64 99
@pointers = internal constant [3 x ptr] [ptr @a, ptr @b, ptr null]
@mutable = internal global [3 x i64] [i64 1, i64 2, i64 3]
@weak = weak constant [3 x i64] [i64 1, i64 2, i64 3]
@late = internal externally_initialized constant [3 x i64] [i64 1, i64 2, i64 3]
@large = internal constant [33 x i64] zeroinitializer
@poisoned = internal constant [3 x i64] [i64 1, i64 poison, i64 3]
@calls = internal constant [2 x ptr] [ptr @table_int, ptr @table_ptr]
define i64 @table_int(i64 %i) {
  %p = getelementptr [3 x i64], ptr @ints, i64 0, i64 %i
  %v = load i64, ptr %p
  ret i64 %v
}
define i64 @table_ptr(i64 %i) {
  %p = getelementptr [3 x ptr], ptr @pointers, i64 0, i64 %i
  %v = load ptr, ptr %p
  %null = icmp eq ptr %v, null
  br i1 %null, label %empty, label %read
read:
  %answer = load i64, ptr %v
  ret i64 %answer
empty:
  ret i64 -1
}
; Source optimization used the table's NULL entry to replace the pointer test.
define i64 @source_null_index(i32 %i) {
  %null = icmp eq i32 %i, 2
  br i1 %null, label %empty, label %read
read:
  %index = zext i32 %i to i64
  %p = getelementptr [3 x ptr], ptr @pointers, i64 0, i64 %index
  %v = load ptr, ptr %p
  %answer = load i64, ptr %v
  ret i64 %answer
empty:
  ret i64 -1
}
; A wide source index can wrap onto the NULL element despite this guard.
define i64 @source_null_wrap(i64 %i) {
  %guard = icmp eq i64 %i, 2
  br i1 %guard, label %empty, label %lookup
lookup:
  %p = getelementptr [3 x ptr], ptr @pointers, i64 0, i64 %i
  %v = load ptr, ptr %p
  %null = icmp eq ptr %v, null
  br i1 %null, label %empty, label %read
read:
  %answer = load i64, ptr %v
  ret i64 %answer
empty:
  ret i64 -1
}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(name, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, text=True, capture_output=True)
        (a.out / (name + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(argv=argv, returncode=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    ir = IR
    for name, array, element, operation in [
        ('mutable', 'mutable', '[3 x i64]', 'load i64'),
        ('weak', 'weak', '[3 x i64]', 'load i64'),
        ('late', 'late', '[3 x i64]', 'load i64'),
        ('large', 'large', '[33 x i64]', 'load i64'),
        ('poisoned', 'poisoned', '[3 x i64]', 'load i64'),
        ('mismatched', 'ints', '[4 x i64]', 'load i64'),
        ('volatile', 'ints', '[3 x i64]', 'load volatile i64'),
        ('atomic', 'ints', '[3 x i64]', 'load atomic i64'),
    ]:
        suffix = ' monotonic, align 8' if name == 'atomic' else ', align 8'
        ir += f'''define i64 @keep_{name}(i64 %i) {{
  %p = getelementptr {element}, ptr @{array}, i64 0, i64 %i
  %v = {operation}, ptr %p{suffix}
  ret i64 %v
}}
'''
    ir += '''define ptr @keep_function(i64 %i) {
  %p = getelementptr [2 x ptr], ptr @calls, i64 0, i64 %i
  %v = load ptr, ptr %p
  ret ptr %v
}
'''
    (a.out / 'source.ll').write_text(ir)
    run('assemble', ['llvm-as-18', a.out / 'source.ll', '-o', a.out / 'source.bc'])
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-constant-table-loads,verify']
    first = json.loads(run('lower', [*opt, a.out / 'source.bc', '-o', a.out / 'fixed.bc']))
    second = json.loads(run('repeat', [*opt, a.out / 'fixed.bc', '-o', a.out / 'twice.bc']))
    assert first == dict(pointer_table_loads=3, integer_table_loads=1, functions=4), first
    assert second == dict(pointer_table_loads=0, integer_table_loads=0, functions=0), second
    text = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert text.splitlines()[1:] == twice.splitlines()[1:]
    for name in ('mutable', 'weak', 'late', 'large', 'poisoned', 'mismatched', 'volatile', 'atomic', 'function'):
        body = text.split('@keep_' + name + '(', 1)[1].split('\n}', 1)[0]
        assert 'load ' in body, name
    pointer_body = text.split('@table_ptr(', 1)[1].split('\n}', 1)[0]
    assert 'load ptr' not in pointer_body and 'phi ptr' in pointer_body
    guarded_body = text.split('@source_null_index(', 1)[1].split('\n}', 1)[0]
    assert '[ null,' not in guarded_body
    wrapped_body = text.split('@source_null_wrap(', 1)[1].split('\n}', 1)[0]
    assert '[ null,' in wrapped_body
    assert 'ptrtoint' not in text and 'inttoptr' not in text
    # Execute both IR algorithms on the host as a compiler diagnostic. These
    # are allocated-object-valid indices, including modular GEP wraparound.
    libraries = []
    for label in ('source', 'fixed'):
        run(label + '-host-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu',
            '-relocation-model=pic', '-filetype=obj', a.out / (label + '.bc'),
            '-o', a.out / (label + '.o')])
        run(label + '-host-library', ['clang-18', '-shared', a.out / (label + '.o'),
            '-o', a.out / (label + '.so')])
        libraries.append(ctypes.CDLL(str((a.out / (label + '.so')).resolve())))
    cases = [base + i for base in (0, 1 << 61, -(1 << 61)) for i in range(3)]
    for name in ('table_int', 'table_ptr', 'source_null_wrap'):
        functions = [getattr(lib, name) for lib in libraries]
        for function in functions:
            function.argtypes, function.restype = [ctypes.c_int64], ctypes.c_uint64
        for i in cases:
            assert functions[0](i) == functions[1](i), (name, i)
    functions = [lib.source_null_index for lib in libraries]
    for function in functions:
        function.argtypes, function.restype = [ctypes.c_uint32], ctypes.c_uint64
    for i in range(3):
        assert functions[0](i) == functions[1](i), ('source_null_index', i)
    # Do not execute an invalid source load. The lowering's UB-domain choice
    # must retain an existing non-NULL reference after the source NULL test.
    assert functions[1](3) == 12
    run('native-input', ['opt-18', '-mtriple=x86_64-pc-linux-gnu', a.out / 'source.bc',
        '-o', a.out / 'native.bc'])
    run('native-unchanged', [*opt, a.out / 'native.bc', '-o', a.out / 'native-fixed.bc'])
    native = run('native-ir', ['llvm-dis-18', a.out / 'native.bc', '-o', '-'])
    native_fixed = run('native-fixed-ir', ['llvm-dis-18', a.out / 'native-fixed.bc', '-o', '-'])
    assert native.splitlines()[1:] == native_fixed.splitlines()[1:]
    summary = dict(pointer_origins_preserved=True, scalar_values_preserved=True,
        modular_gep_indices_preserved=True, host_comparisons=3*len(cases)+3,
        source_index_based_null_test_preserved=True,
        mutable_weak_volatile_atomic_and_mismatched_objects_excluded=True,
        function_tables_excluded=True, native_unchanged=True, idempotent=True,
        stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
