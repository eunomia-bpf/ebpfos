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
    assert first == dict(pointer_table_loads=3, integer_table_loads=2,
                         finite_global_reads=1, constant_byte_copies=0, functions=6), first
    assert second == dict(pointer_table_loads=0, integer_table_loads=0, finite_global_reads=0, constant_byte_copies=0, functions=0), second
    text = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert text.splitlines()[1:] == twice.splitlines()[1:]
    for name in ('mutable', 'weak', 'late', 'large', 'poisoned', 'volatile', 'atomic', 'function'):
        body = text.split('@keep_' + name + '(', 1)[1].split('\n}', 1)[0]
        assert 'load ' in body, name
    # A different GEP array view still addresses the actual three-cell
    # allocation. The dense-storage rule preserves its complete byte offset.
    assert 'load ' not in text.split('@keep_mismatched(', 1)[1].split('\n}', 1)[0]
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
    for name in ('table_int', 'table_ptr', 'source_null_wrap', 'keep_mismatched'):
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
    # Dense packed records are LLVM's equivalent representation of a nested
    # pointer table. Preserve original addresses and NULL; refuse padding,
    # mutable storage, excessive capacity and volatile accesses.
    dense = IR.split('@ints', 1)[0] + '''
@a = internal constant i64 12
@b = internal constant i64 99
@dense = internal constant <{[2 x ptr], [126 x ptr]}> <{[2 x ptr] [ptr @a, ptr @b], [126 x ptr] zeroinitializer}>
@mutable = internal global <{[2 x ptr], [126 x ptr]}> zeroinitializer
@capacity = internal constant <{[2 x ptr], [127 x ptr]}> zeroinitializer
@padding = internal constant {i8, [128 x ptr]} zeroinitializer
'''
    for name, storage, operation in [('dense', 'dense', 'load'),
            ('mutable', 'mutable', 'load'), ('capacity', 'capacity', 'load'),
            ('padding', 'padding', 'load'), ('volatile', 'dense', 'load volatile')]:
        dense += f'''define i64 @read_{name}(i64 %index) {{
  %p = getelementptr [128 x ptr], ptr @{storage}, i64 0, i64 %index
  %v = {operation} ptr, ptr %p
  %empty = icmp eq ptr %v, null
  br i1 %empty, label %null, label %read
null:
  ret i64 -1
read:
  %answer = load i64, ptr %v
  ret i64 %answer
}}
'''
    (a.out / 'dense-source.ll').write_text(dense)
    run('dense-assemble', ['llvm-as-18', a.out / 'dense-source.ll', '-o', a.out / 'dense-source.bc'])
    counts = json.loads(run('dense-lower', [*opt, a.out / 'dense-source.bc', '-o', a.out / 'dense-fixed.bc']))
    assert counts == dict(pointer_table_loads=1, integer_table_loads=0, finite_global_reads=0, constant_byte_copies=0, functions=1), counts
    dense_text = run('dense-fixed-ir', ['llvm-dis-18', a.out / 'dense-fixed.bc', '-o', '-'])
    assert 'load ptr' not in dense_text.split('@read_dense(', 1)[1].split('\n}', 1)[0]
    for name in ('mutable', 'capacity', 'padding', 'volatile'):
        assert 'load ' in dense_text.split('@read_' + name + '(', 1)[1].split('\n}', 1)[0]
    dense_libraries = []
    for label in ('dense-source', 'dense-fixed'):
        run(label + '-host-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu',
            '-relocation-model=pic', '-filetype=obj', a.out / (label + '.bc'), '-o', a.out / (label + '.o')])
        run(label + '-host-library', ['clang-18', '-shared', a.out / (label + '.o'), '-o', a.out / (label + '.so')])
        dense_libraries.append(ctypes.CDLL(str((a.out / (label + '.so')).resolve())))
    for library in dense_libraries:
        function = library.read_dense
        function.argtypes, function.restype = [ctypes.c_int64], ctypes.c_int64
        for base in (0, 1 << 61, -(1 << 61)):
            for index in range(128):
                assert function(base + index) == (12 if index == 0 else 99 if index == 1 else -1)
    # Larger narrow-integer tables keep at most 32 selectable scalar words.
    packed_ir = 'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
    packed_values = {}
    for bits, count in ((4, 129), (8, 255), (16, 100), (32, 61)):
        values = [((i * 1009) ^ (i << 7) ^ 0x9abcdef1) & ((1 << bits) - 1) for i in range(count)]
        packed_values[bits] = values
        array = f'[{count} x i{bits}]'
        packed_ir += f'@packed_{bits} = internal constant {array} [' + ', '.join(f'i{bits} {v}' for v in values) + ']\n'
        packed_ir += f"""define i64 @packed_{bits}(i64 %index) {{
  %p = getelementptr {array}, ptr @packed_{bits}, i64 0, i64 %index
  %v = load i{bits}, ptr %p
  %answer = zext i{bits} %v to i64
  ret i64 %answer
}}
""".replace(f'@packed_{bits}(i64', f'@read_packed_{bits}(i64')
    # Partial storage widths cannot be split into equal power-of-two lanes;
    # excessive tables keep their source loads, as do volatile/atomic reads.
    for name, bits, count, operation in (('capacity', 8, 257, 'load'),
            ('partial', 24, 33, 'load'), ('volatile', 16, 100, 'load volatile'),
            ('atomic', 16, 100, 'load atomic')):
        array = f'[{count} x i{bits}]'
        packed_ir += f'@packed_keep_{name} = internal constant {array} zeroinitializer\n'
        suffix = ' monotonic, align 2' if name == 'atomic' else ''
        packed_ir += f"""define i{bits} @packed_keep_{name}_read(i64 %index) {{
  %p = getelementptr {array}, ptr @packed_keep_{name}, i64 0, i64 %index
  %v = {operation} i{bits}, ptr %p{suffix}
  ret i{bits} %v
}}
"""
    (a.out / 'packed-source.ll').write_text(packed_ir)
    run('packed-assemble', ['llvm-as-18', a.out / 'packed-source.ll', '-o', a.out / 'packed-source.bc'])
    counts = json.loads(run('packed-lower', [*opt, a.out / 'packed-source.bc', '-o', a.out / 'packed-fixed.bc']))
    assert counts == dict(pointer_table_loads=0, integer_table_loads=4, finite_global_reads=0, constant_byte_copies=0, functions=4), counts
    packed_text = run('packed-fixed-ir', ['llvm-dis-18', a.out / 'packed-fixed.bc', '-o', '-'])
    for bits in packed_values:
        body = packed_text.split(f'@read_packed_{bits}(', 1)[1].split('\n}', 1)[0]
        assert 'load ' not in body and 'table.cell' in body
        assert body.count('select ') <= 31, body
    for name in ('capacity', 'partial', 'volatile', 'atomic'):
        assert 'load ' in packed_text.split(f'@packed_keep_{name}_read(', 1)[1].split('\n}', 1)[0], name
    counts = json.loads(run('packed-repeat', [*opt, a.out / 'packed-fixed.bc', '-o', a.out / 'packed-twice.bc']))
    assert counts == dict(pointer_table_loads=0, integer_table_loads=0, finite_global_reads=0, constant_byte_copies=0, functions=0)
    libraries = []
    for label in ('packed-source', 'packed-fixed'):
        run(label + '-host-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu',
            '-relocation-model=pic', '-filetype=obj', a.out / (label + '.bc'), '-o', a.out / (label + '.o')])
        run(label + '-host-library', ['clang-18', '-shared', a.out / (label + '.o'), '-o', a.out / (label + '.so')])
        libraries.append(ctypes.CDLL(str((a.out / (label + '.so')).resolve())))
    packed_cases = 0
    for bits, values in packed_values.items():
        functions = [getattr(lib, f'read_packed_{bits}') for lib in libraries]
        for function in functions:
            function.argtypes, function.restype = [ctypes.c_int64], ctypes.c_uint64
        # Non-inbounds GEP multiplication can wrap back into this exact array.
        period = 64 - (max(1, (bits + 7) // 8).bit_length() - 1)
        bases = [0] if period == 64 else [0, 1 << period, -(1 << period)]
        for base in bases:
            for index, expected in enumerate(values):
                for function in functions: assert function(base + index) == expected, (bits, base, index)
                packed_cases += 1
    # Small actual maxima must survive packing, including a partial last
    # word. Zero and full-width maxima must not create a zero divisor; use
    # unsigned maxima so high-bit values are not mistaken for negatives.
    bounded_ir = 'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
    bounded_values = {}
    for bits in (4, 8, 16, 32):
        for maximum in (0, 1, (1 << (bits-1)) + 1, (1 << bits)-2, (1 << bits)-1):
            name = f'bounded_{bits}_{maximum}'
            values = [0 if not maximum else (i*13+3) % (maximum+1) for i in range(33)]
            values[-1] = maximum
            bounded_values[name] = values
            array = f'[33 x i{bits}]'
            bounded_ir += f'@{name} = internal constant {array} [' + ', '.join(f'i{bits} {v}' for v in values) + ']\n'
            bounded_ir += f'''define i64 @read_{name}(i64 %index) {{
 %p = getelementptr {array}, ptr @{name}, i64 0, i64 %index
 %v = load i{bits}, ptr %p
 %answer = zext i{bits} %v to i64
 ret i64 %answer
}}
'''
    (a.out / 'bounded-source.ll').write_text(bounded_ir)
    run('bounded-assemble', ['llvm-as-18', a.out / 'bounded-source.ll', '-o', a.out / 'bounded-source.bc'])
    counts = json.loads(run('bounded-lower', [*opt, a.out / 'bounded-source.bc', '-o', a.out / 'bounded-fixed.bc']))
    assert counts['integer_table_loads'] == len(bounded_values), counts
    bounded_text = run('bounded-fixed-ir', ['llvm-dis-18', a.out / 'bounded-fixed.bc', '-o', '-'])
    for name in bounded_values:
        _, width, maximum = name.split('_'); width, maximum = int(width), int(maximum)
        body = bounded_text.split('@read_' + name + '(', 1)[1].split('\n}', 1)[0]
        assert 'load ' not in body, name
        assert ('urem ' in body) == (0 < maximum < (1 << width)-1), name
    assert not any(json.loads(run('bounded-repeat', [*opt, a.out / 'bounded-fixed.bc', '-o', a.out / 'bounded-twice.bc'])).values())
    libraries = []
    for label in ('bounded-source', 'bounded-fixed'):
        run(label + '-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic', '-filetype=obj', a.out / (label + '.bc'), '-o', a.out / (label + '.o')])
        run(label + '-library', ['clang-18', '-shared', a.out / (label + '.o'), '-o', a.out / (label + '.so')])
        libraries.append(ctypes.CDLL(str((a.out / (label + '.so')).resolve())))
    bounded_cases = 0
    for name, values in bounded_values.items():
        width = int(name.split('_')[1]); period = 64 - (max(1, (width+7)//8).bit_length()-1)
        for base in ([0] if period == 64 else [0, 1 << period, -(1 << period)]):
            for index, expected in enumerate(values):
                for lib in libraries:
                    f = getattr(lib, 'read_' + name); f.argtypes, f.restype = [ctypes.c_int64], ctypes.c_uint64
                    assert f(base+index) == expected, (name, base, index)
                bounded_cases += 1
    summary = dict(pointer_origins_preserved=True, scalar_values_preserved=True,
        modular_gep_indices_preserved=True, host_comparisons=4*len(cases)+3,
        source_index_based_null_test_preserved=True,
        mutable_weak_volatile_atomic_and_undefined_objects_excluded=True,
        actual_allocation_preserved_through_array_views=True,
        function_tables_excluded=True, native_unchanged=True, idempotent=True,
        packed_integer_host_cases=packed_cases, packed_selection_limit=32,
        bounded_cell_host_cases=bounded_cases,
        dense_pointer_host_cases=384, dense_pointer_exclusions=4,
        packed_capacity_partial_volatile_atomic_excluded=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
