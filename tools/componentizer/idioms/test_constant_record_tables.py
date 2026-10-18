#!/usr/bin/env python3
"""Mandatory immutable record walks expose real field values, not new bounds."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess

RECORD = '{ i16, i8, i8, i32, i32 }'
ROWS = f'[{RECORD} {{ i16 1, i8 2, i8 3, i32 71, i32 5 }}, {RECORD} {{ i16 3, i8 1, i8 2, i32 83, i32 9 }}, {RECORD} {{ i16 5, i8 3, i8 4, i32 97, i32 11 }}, {RECORD} zeroinitializer]'


def walk(name, table='records', start=0, step=1, header='load i16', body='load i32'):
    order = ' monotonic, align 2' if 'atomic' in header else ', align 2'
    return f'''define i64 @{name}(i64 %salt, ptr %out) {{
entry:
  %first = getelementptr %record, ptr @{table}, i64 {start}
  br label %header
header:
  %cursor = phi ptr [ %first, %entry ], [ %next, %body ]
  %sum = phi i64 [ %salt, %entry ], [ %added, %body ]
  %bit = {header}, ptr %cursor{order}
  %stop = icmp eq i16 %bit, 0
  br i1 %stop, label %done, label %body
body:
  %field = getelementptr %record, ptr %cursor, i64 0, i32 3
  %value = {body}, ptr %field, align 4
  %wide = zext i32 %value to i64
  %added = add i64 %sum, %wide
  %old = atomicrmw xor ptr %out, i64 %added seq_cst, align 8
  %next = getelementptr %record, ptr %cursor, i64 {step}
  br label %header
done:
  ret i64 %sum
}}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, text=True, capture_output=True)
        (a.out/(label+'.log')).write_text(result.stdout+result.stderr)
        commands.append(dict(argv=argv, returncode=result.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        result.check_returncode()
        return result.stdout

    text = f'''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
%record = type {RECORD}
@records = internal constant [4 x %record] {ROWS.replace(RECORD, '%record')}
@mutable = internal global [4 x %record] {ROWS.replace(RECORD, '%record')}
@weak = weak constant [4 x %record] {ROWS.replace(RECORD, '%record')}
@late = internal externally_initialized constant [4 x %record] {ROWS.replace(RECORD, '%record')}
@poisoned = internal constant [4 x %record] {ROWS.replace(RECORD, '%record').replace('i32 83', 'i32 poison')}
'''
    text += walk('walk')
    controls = ['mutable', 'weak', 'late', 'volatile', 'atomic', 'skip', 'reverse', 'middle']
    for name in ('mutable', 'weak', 'late'):
        text += walk('keep_'+name, table=name)
    text += walk('keep_volatile', header='load volatile i16', body='load volatile i32')
    text += walk('keep_atomic', header='load atomic i16')
    text += walk('keep_skip', step=2)
    text += walk('keep_reverse', start=2, step=-1)
    text += walk('keep_middle', start=1)
    text += walk('keep_poison', table='poisoned')
    # A read skipped on some backedges cannot exclude modular pointer wrap.
    optional = '''define i32 @keep_optional(i1 %read, i64 %count) {
entry:
  br label %header
header:
  %p = phi ptr [ @records, %entry ], [ %next, %latch ]
  %i = phi i64 [ 0, %entry ], [ %inc, %latch ]
  %value = phi i32 [ 0, %entry ], [ %answer, %latch ]
  %stop = icmp eq i64 %i, %count
  br i1 %stop, label %done, label %choose
choose:
  br i1 %read, label %body, label %latch
body:
  %field = getelementptr %record, ptr %p, i64 0, i32 3
  %loaded = load i32, ptr %field
  br label %latch
latch:
  %answer = phi i32 [ %loaded, %body ], [ %value, %choose ]
  %next = getelementptr %record, ptr %p, i64 1
  %inc = add i64 %i, 1
  br label %header
done:
  ret i32 %value
}
'''
    text += optional
    # A zero-byte read is legal outside an allocation. It cannot witness the
    # allocation boundary and rule out a wrap on a skipped-read path.
    text += optional.replace('@keep_optional', '@keep_empty_witness').replace(
        '  %stop = icmp eq', '  %empty = load [0 x i8], ptr %p\n  %stop = icmp eq')
    text += '\n%sentinel = type { [16 x i8], i64, i32, i32 }\n'
    def rows(stop):
        return ', '.join('%sentinel { [16 x i8] ' +
            ('zeroinitializer' if i == stop else 'c"ENTRY\\00\\00\\00\\00\\00\\00\\00\\00\\00\\00\\00"') +
            f', i64 {i*17+3}, i32 7, i32 0 }}' for i in range(257))
    text += '@sentinels = internal constant [257 x %sentinel] [' + rows(256) + ']\n'
    text += '@short_sentinel = internal constant [257 x %sentinel] [' + rows(4) + ']\n'
    text += '@no_sentinel = internal constant [257 x %sentinel] [' + rows(-1) + ']\n'
    text += '@mutable_sentinel = internal global [257 x %sentinel] [' + rows(256) + ']\n'
    def sentinel(name, table='sentinels', start=0, step=1, volatile=''):
        return f'''define i64 @{name}(i64 %salt, ptr %out) {{
entry:
 %first = getelementptr %sentinel, ptr @{table}, i64 {start}
 br label %header
header:
 %cursor = phi ptr [ %first, %entry ], [ %next, %header ]
 %sum = phi i64 [ %salt, %entry ], [ %added, %header ]
 %field = getelementptr %sentinel, ptr %cursor, i64 0, i32 1
 %value = load i64, ptr %field
 %added = add i64 %sum, %value
 %old = atomicrmw xor ptr %out, i64 %added seq_cst, align 8
 %next = getelementptr %sentinel, ptr %cursor, i64 {step}
 %tag = load {volatile}i8, ptr %next
 %more = icmp ne i8 %tag, 0
 br i1 %more, label %header, label %done
done:
 ret i64 %added
}}
'''
    text += sentinel('sentinel_walk') + sentinel('sentinel_short', 'short_sentinel')
    sentinel_controls = ['noend', 'mutable', 'volatile', 'skip', 'reverse', 'middle']
    text += sentinel('sentinel_noend', 'no_sentinel')
    text += sentinel('sentinel_mutable', 'mutable_sentinel')
    text += sentinel('sentinel_volatile', volatile='volatile ')
    text += sentinel('sentinel_skip', step=2)
    text += sentinel('sentinel_reverse', start=255, step=-1)
    text += sentinel('sentinel_middle', start=1)
    def predicate(name, write=False, output=False):
        effect = ' %effect = atomicrmw xor ptr %out, i64 %salt seq_cst, align 8\n' if write else ''
        hit = ' %answer = zext i8 %v to i64\n ret i64 %answer' if output else ' ret i64 1'
        return f'''define i64 @{name}(i64 %salt, ptr %out) {{
entry:
 br label %header
header:
 %p = phi ptr [ @sentinels, %entry ], [ %next, %latch ]
 %gate = icmp ne i64 %salt, 0
 br i1 %gate, label %inner, label %latch
inner:
 %i = phi i64 [ 0, %header ], [ %inc, %advance ]
{effect} %at = getelementptr i8, ptr %p, i64 %i
 %v = load i8, ptr %at
 %shift = mul i64 %i, 8
 %bits = lshr i64 %salt, %shift
 %key = trunc i64 %bits to i8
 %equal = icmp eq i8 %v, %key
 br i1 %equal, label %advance, label %latch
advance:
 %inc = add i64 %i, 1
 %more = icmp ult i64 %inc, 4
 br i1 %more, label %inner, label %hit
latch:
 %next = getelementptr %sentinel, ptr %p, i64 1
 %tag = load i8, ptr %next
 %again = icmp ne i8 %tag, 0
 br i1 %again, label %header, label %miss
hit:
{hit}
miss:
 ret i64 0
}}
'''
    text += predicate('nested_predicate')
    text += predicate('keep_predicate_write', write=True)
    text += predicate('keep_predicate_output', output=True)
    (a.out/'source.ll').write_text(text)
    run('assemble', ['llvm-as-18', a.out/'source.ll', '-o', a.out/'source.bc'])
    opt = ['opt-18', '-load-pass-plugin='+str(a.plugin.resolve()), '-passes=ebpfos-constant-table-loads,verify']
    stats = json.loads(run('lower', [*opt, a.out/'source.bc', '-o', a.out/'fixed.bc']))
    # Two exact fields of the complete table, plus the initialized sentinel
    # field of the table whose other field is poison. No invented field value.
    assert stats == dict(functions=7, integer_table_loads=8, pointer_table_loads=0, finite_global_reads=0, constant_byte_copies=0), stats
    fixed = run('fixed-ir', ['llvm-dis-18', a.out/'fixed.bc', '-o', '-'])
    def body(name):
        return fixed.split('@'+name+'(', 1)[1].split('\n}', 1)[0]
    assert 'load ' not in body('walk') and 'atomicrmw xor' in body('walk')
    for name in controls+['optional', 'empty_witness']:
        assert 'load ' in body('keep_'+name), name
    assert 'load i32' in body('keep_poison')
    for name in ('sentinel_walk', 'sentinel_short'):
        assert 'load i8' not in body(name) and 'record.sentinel.more' in body(name), name
        assert 'record.sentinel.pointer' in body(name) and 'atomicrmw xor' in body(name), name
    for name in sentinel_controls:
        assert 'load ' in body('sentinel_'+name), name
    assert 'call i1 @nested_predicate.record.predicate' in body('nested_predicate')
    assert 'load i8' not in body('nested_predicate')
    assert 'load i8' in body('keep_predicate_write') and 'atomicrmw xor' in body('keep_predicate_write')
    assert 'load i8' in body('keep_predicate_output')
    assert 'ptrtoint' not in fixed and 'inttoptr' not in fixed
    repeated = json.loads(run('repeat', [*opt, a.out/'fixed.bc', '-o', a.out/'twice.bc']))
    assert repeated == dict(functions=0, integer_table_loads=0, pointer_table_loads=0, finite_global_reads=0, constant_byte_copies=0), repeated
    libraries = []
    for label in ('source', 'fixed'):
        run(label+'-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic',
            '-filetype=obj', a.out/(label+'.bc'), '-o', a.out/(label+'.o')])
        run(label+'-library', ['clang-18', '-shared', a.out/(label+'.o'), '-o', a.out/(label+'.so')])
        libraries.append(ctypes.CDLL(str((a.out/(label+'.so')).resolve())))
    for library in libraries:
        library.walk.argtypes = [ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)]
        library.walk.restype = ctypes.c_uint64
    for salt in range(64):
        results = []
        for library in libraries:
            output = ctypes.c_uint64((salt << 32) | salt)
            results.append((library.walk(salt, ctypes.byref(output)), output.value))
        assert results[0] == results[1], (salt, results)
    for name in ('sentinel_walk', 'sentinel_short'):
        for salt in range(64):
            results = []
            for library in libraries:
                f = getattr(library, name)
                f.argtypes, f.restype = [ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)], ctypes.c_uint64
                output = ctypes.c_uint64((salt << 32) | salt)
                results.append((f(salt, ctypes.byref(output)), output.value))
            assert results[0] == results[1], (name, salt, results)
    for name in ('nested_predicate', 'keep_predicate_write', 'keep_predicate_output'):
        for salt in [*range(257), 0x52544e45, 0x5453414c]:
            results = []
            for library in libraries:
                f = getattr(library, name)
                f.argtypes, f.restype = [ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)], ctypes.c_uint64
                output = ctypes.c_uint64(salt)
                results.append((f(salt, ctypes.byref(output)), output.value))
            assert results[0] == results[1], (name, salt, results)
    run('native-input', ['opt-18', '-mtriple=x86_64-pc-linux-gnu', a.out/'source.bc', '-o', a.out/'native.bc'])
    run('native-unchanged', [*opt, a.out/'native.bc', '-o', a.out/'native-fixed.bc'])
    native = run('native-ir', ['llvm-dis-18', a.out/'native.bc', '-o', '-'])
    native_fixed = run('native-fixed-ir', ['llvm-dis-18', a.out/'native-fixed.bc', '-o', '-'])
    assert native.splitlines()[1:] == native_fixed.splitlines()[1:]
    summary = dict(exact_non_power_of_two_record_walk=True, original_atomic_updates_preserved=True,
        host_comparisons=969, readonly_nested_predicate_outlined=True, writes_and_ssa_outputs_not_outlined=True, latch_sentinel_and_interior_terminator=True,
        no_terminator_and_middle_start_excluded=True,
        skipped_read_wrap_excluded=True, non_unit_and_reverse_steps_excluded=True,
        mutable_interposable_atomic_volatile_and_poison_fields_excluded=True,
        native_unchanged=True, idempotent=True, stock_admission_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
