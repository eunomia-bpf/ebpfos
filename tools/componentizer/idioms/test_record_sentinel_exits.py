#!/usr/bin/env python3
"""Test mandatory next-row sentinels before an early exit, including side effects."""
import argparse
import ctypes
import json
from pathlib import Path
import random
import subprocess


def source(name, table='rows', step=1, start=0, volatile='', optional=False, double=False):
    gate = 'br i1 %skip, label %latch, label %check' if optional else 'br label %check'
    second = '''  %at = getelementptr %row, ptr %next, i64 0, i32 1
  %other = load i32, ptr %at
  %end2 = icmp eq i32 %other, 0
  br i1 %end2, label %done, label %payload
payload:
''' if double else ''
    return f'''define i64 @{name}(i32 %key, i64 %salt, ptr %out, i1 %skip) {{
entry:
  %first = getelementptr %row, ptr @{table}, i64 {start}
  %bypass = icmp eq i32 %key, 4294967295
  br i1 %bypass, label %empty, label %header
header:
  %p = phi ptr [ %first, %entry ], [ %next, %latch ]
  %sum = phi i64 [ %salt, %entry ], [ %added, %latch ]
  %next = getelementptr %row, ptr %p, i64 {step}
  {gate}
check:
  %tag = load {volatile}i8, ptr %next, align 1
  %end = icmp eq i8 %tag, 0
  br i1 %end, label %done, label %{('second' if double else 'payload')}
{('second:' if double else '')}
{second if double else 'payload:'}
  %field = getelementptr %row, ptr %p, i64 0, i32 1
  %v = load i32, ptr %field, align 4
  %wide = zext i32 %v to i64
  %new = add i64 %sum, %wide
  %old = atomicrmw xor ptr %out, i64 %new seq_cst, align 8
  %hit = icmp eq i32 %key, %v
  br i1 %hit, label %hit_exit, label %latch
latch:
  %added = phi i64 [ %new, %payload ]{(', [ %sum, %header ]' if optional else '')}
  br label %header
hit_exit:
  ret i64 %new
done:
  ret i64 %sum
empty:
  ret i64 %salt
}}
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (a.out/(label+'.log')).write_text(result.stdout+result.stderr)
        commands.append(dict(argv=argv, rc=result.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result.stdout

    row = '%row { i8 1, i32 17 }, %row { i8 2, i32 23 }, %row { i8 3, i32 29 }, %row zeroinitializer'
    text = '''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
%row = type { i8, i32 }
'''
    for n, linkage in [('rows', 'internal constant'), ('mutable', 'internal global'), ('weak', 'weak constant'), ('late', 'internal externally_initialized constant')]:
        text += f'@{n} = {linkage} [4 x %row] [{row}]\n'
    text += f'@noend = internal constant [4 x %row] [{row.replace("%row zeroinitializer", "%row { i8 4, i32 31 }")}]\n'
    text += source('early')+source('double_exit', double=True)
    controls = dict(mutable=dict(table='mutable'), weak=dict(table='weak'), late=dict(table='late'), volatile=dict(volatile='volatile '), skip=dict(step=2), reverse=dict(start=2, step=-1), middle=dict(start=1), noend=dict(table='noend'), optional=dict(optional=True))
    for n, kwargs in controls.items():
        text += source('keep_'+n, **kwargs)
    text += """
%mixed = type { i8, ptr, i64, i64 }
%odd = type { i8, ptr, i64 }
@point_a = internal global i8 1
@point_b = internal global i8 2
@mixed = internal constant [4 x %mixed] [%mixed { i8 1, ptr @point_a, i64 17, i64 0 }, %mixed { i8 2, ptr @point_b, i64 23, i64 0 }, %mixed { i8 3, ptr @point_a, i64 29, i64 0 }, %mixed { i8 4, ptr null, i64 31, i64 0 }]
@mixed_mutable = internal global [4 x %mixed] zeroinitializer
@odd = internal constant [4 x %odd] zeroinitializer
"""
    def chained(name, table='mixed', cell='mixed', scalar='i64', offset=2, volatile='', padding=False):
        field = 'i8, ptr %next, i64 1' if padding else f'%{cell}, ptr %next, i64 0, i32 {offset}'
        width = 'i8' if padding else scalar
        extend = '' if width == 'i64' else f'  %wide = zext {width} %value to i64\n'
        value = '%value' if width == 'i64' else '%wide'
        return f"""define i64 @{name}(i64 %index) {{
entry:
  %row = getelementptr [4 x %{cell}], ptr @{table}, i64 0, i64 %index
  %next = getelementptr %{cell}, ptr %row, i64 1
  %address = getelementptr {field}
  %value = load {volatile}{width}, ptr %address, align 1
{extend}  %slot = getelementptr %{cell}, ptr %next, i64 0, i32 1
  %p = load ptr, ptr %slot, align 8
  %same = icmp eq ptr %p, @point_b
  %id = select i1 %same, i64 1024, i64 2048
  %answer = xor i64 {value}, %id
  ret i64 %answer
}}
"""
    text += chained('chained_field')
    chain_controls = dict(mutable=dict(table='mixed_mutable'), volatile=dict(volatile='volatile '), partial=dict(scalar='i32'), padding=dict(padding=True), odd=dict(table='odd', cell='odd'))
    for n, kwargs in chain_controls.items():
        text += chained('chain_keep_'+n, **kwargs)
    (a.out/'source.ll').write_text(text)
    run('assemble', ['llvm-as-18', a.out/'source.ll', '-o', a.out/'source.bc'])
    flags = ['opt-18', '-load-pass-plugin='+str(a.plugin.resolve()), '-passes=ebpfos-constant-table-loads,verify']
    run('transform', [*flags, a.out/'source.bc', '-o', a.out/'fixed.bc'])
    ir = run('disassemble', ['llvm-dis-18', a.out/'fixed.bc', '-o', '-'])
    body = lambda n: ir.split('@'+n+'(', 1)[1].split('\n}', 1)[0]
    for n in ['early', 'double_exit']:
        assert 'record.sentinel.more' in body(n) and 'atomicrmw xor' in body(n), n
    for n in controls:
        assert 'record.sentinel.more' not in body('keep_'+n), n
    assert 'load ' not in body('chained_field')
    for n in chain_controls:
        assert 'load ' in body('chain_keep_'+n), n
    stats = json.loads(run('repeat', [*flags, a.out/'fixed.bc', '-o', a.out/'twice.bc']))
    assert not any(stats.values()), stats
    libraries = []
    for n in ['source', 'fixed']:
        run(n+'-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic', '-filetype=obj', a.out/(n+'.bc'), '-o', a.out/(n+'.o')])
        run(n+'-library', ['clang-18', '-shared', a.out/(n+'.o'), '-o', a.out/(n+'.so')])
        libraries.append(ctypes.CDLL(str((a.out/(n+'.so')).resolve())))
    rng = random.Random(831)
    for n in ['early', 'double_exit']:
        for i in range(8192):
            key = [0, 17, 23, 29, 31, 4294967295][i % 6] if i < 4096 else rng.getrandbits(32)
            salt, initial = rng.getrandbits(64), rng.getrandbits(64)
            results = []
            for lib in libraries:
                fn = getattr(lib, n)
                fn.argtypes, fn.restype = [ctypes.c_uint32, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64), ctypes.c_bool], ctypes.c_uint64
                out = ctypes.c_uint64(initial)
                results.append((fn(key, salt, ctypes.byref(out), False), out.value))
            assert results[0] == results[1], (n, key, salt, results)
    # All indices below name real rows after the original 64-bit GEP wrap.
    for i in range(8192):
        row = i % 4
        index = ((rng.randrange(32) << 59) + row - 1) & ((1 << 64)-1)
        values = []
        for lib in libraries:
            fn = lib.chained_field
            fn.argtypes, fn.restype = [ctypes.c_uint64], ctypes.c_uint64
            values.append(fn(index))
        assert values[0] == values[1], (index, values)
    result = dict(host_pairs=24576, negative_groups=len(controls)+len(chain_controls), modular_chained_fields=True, duplicate_cursor_exit=True, early_entry_exit=True, atomic_effects_preserved=True, idempotent=True, execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
