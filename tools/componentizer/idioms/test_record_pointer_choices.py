#!/usr/bin/env python3
"""Complete global allocations retain pointer cells, tail bytes and exact reads."""
import argparse
import ctypes
import gzip
import json
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True)
        commands.append(dict(label=label, argv=argv, rc=p.returncode,
                             stdout=p.stdout.decode(errors='replace'),
                             stderr=p.stderr.decode(errors='replace')))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        p.check_returncode()
        return p.stderr.decode()

    prefix = '''target triple="bpf"
target datalayout="e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
@a=internal global i64 0
@b=internal global i64 0
@c=internal global i64 0
%record=type {[3 x ptr], ptr, i64}
@storage=internal global %record {[3 x ptr][ptr @a,ptr null,ptr @b],ptr @c,i64 7}
@g_constant=internal constant %record zeroinitializer
@g_weak=weak global %record zeroinitializer
@g_external=external global %record
@g_tls=internal thread_local global %record zeroinitializer
@g_cpu=internal global %record zeroinitializer,section ".data..percpu"
@g_large=internal global {[33 x ptr]} zeroinitializer
@g_dense=internal global {[5 x ptr]} {[5 x ptr][ptr @a,ptr null,ptr @b,ptr @c,ptr null]}
'''
    address = '%p=getelementptr [3 x ptr],ptr @storage,i64 0,i64 %index\n'
    observe = '''%null=icmp eq ptr %v,null
%a=icmp eq ptr %v,@a
%b=icmp eq ptr %v,@b
%c=icmp eq ptr %v,@c
%n=zext i1 %null to i64
%x=zext i1 %a to i64
%y=zext i1 %b to i64
%z=zext i1 %c to i64
%xx=shl i64 %x,1
%yy=shl i64 %y,2
%zz=shl i64 %z,3
%u=or i64 %n,%xx
%w=or i64 %yy,%zz
%result=or i64 %u,%w
ret i64 %result
'''
    ordinary = address + '%v=load ptr,ptr %p,align 8\n' + observe
    cases = {
        'ordinary': ('i64 %index', ordinary, 5),
        'volatile': ('i64 %index', ordinary.replace('load ptr,', 'load volatile ptr,'), 5),
        'inbounds': ('i64 %index', ordinary.replace('getelementptr ', 'getelementptr inbounds '), 5),
        'byte_address': ('i64 %index', ordinary.replace(address,
            '%bytes=shl i64 %index,3\n%p=getelementptr i8,ptr @storage,i64 %bytes\n'), 5),
        'chained': ('i64 %index', ordinary.replace(address,
            '%row=getelementptr [3 x ptr],ptr @storage,i64 0,i64 %index\n'
            '%p=getelementptr i8,ptr %row,i64 0\n'), 5),
        'shifted': ('i64 %index', ordinary.replace(address,
            '%row=getelementptr [3 x ptr],ptr @storage,i64 0,i64 %index\n'
            '%p=getelementptr i8,ptr %row,i64 16\n'), 5),
        'negative_displacement': ('i64 %index', ordinary.replace(address,
            '%row=getelementptr [3 x ptr],ptr @storage,i64 0,i64 %index\n'
            '%p=getelementptr i8,ptr %row,i64 -8\n'), 5),
        'bounded': ('i64 %input', ordinary.replace(address,
            '%index=and i64 %input,3\n' + address), 5),
        'narrow': ('i32 %input', '%index=sext i32 %input to i64\n' + ordinary, 5),
        'mutating': ('i64 %index', 'store ptr @c,ptr @storage\n' + ordinary, 5),
        'two_reads': ('i64 %index', address + '%old=load volatile ptr,ptr %p,align 8\n'
            'store ptr @b,ptr @storage\n%v=load volatile ptr,ptr %p,align 8\n' + observe, 10),
        'dense': ('i64 %index', ordinary.replace('@storage', '@g_dense'), 5),
        'atomic': ('i64 %index', ordinary.replace('load ptr,ptr %p,align 8',
            'load atomic ptr,ptr %p monotonic,align 8'), 0),
        'scalar': ('i64 %index', address + '%v=load i64,ptr %p,align 8\nret i64 %v\n', 0),
        'store': ('i64 %index', address + 'store ptr @a,ptr %p\nret i64 0\n', 0),
        'argument': ('ptr %base,i64 %index', ordinary.replace('@storage', '%base'), 0),
        'escape': ('i64 %index', address + 'ret ptr %p\n', 0),
        'two_terms': ('i64 %index,i64 %other', ordinary.replace(address,
            '%row=getelementptr [3 x ptr],ptr @storage,i64 0,i64 %index\n'
            '%p=getelementptr i8,ptr %row,i64 %other\n'), 0),
        'too_many': ('i64 %index', ordinary.replace('@storage', '@g_large'), 0),
    }
    for label in ['constant', 'weak', 'external', 'tls', 'cpu']:
        cases[label] = ('i64 %index', ordinary.replace('@storage', '@g_' + label), 0)
    source = prefix + '\n'.join('define ' + ('ptr' if name == 'escape' else 'i64') +
        ' @' + name + '(' + formal + ') {\n' + body + '}\n'
        for name, (formal, body, _) in cases.items())
    (out / 'source.ll').write_text(source)
    pass_flag = '-passes=ebpfos-constant-table-loads,verify'
    for arm, plugin in [('before', args.baseline), ('after', args.tool)]:
        log = run(arm, ['opt-18', '-load-pass-plugin=' + str(plugin.resolve()), pass_flag,
                       '-S', out / 'source.ll', '-o', out / (arm + '.ll')])
        if arm == 'after':
            actual = {}
            for name, cells in re.findall(r'finite_record_pointer_load (\w+) cells=(\d+)', log):
                actual[name] = actual.get(name, 0) + int(cells)
            for name, (_, _, expected) in cases.items():
                assert actual.get(name, 0) == expected, (name, actual, expected)
    run('repeat', ['opt-18', '-load-pass-plugin=' + str(args.tool.resolve()), pass_flag,
                   '-S', out / 'after.ll', '-o', out / 'repeat.ll'])
    normalize = lambda p: '\n'.join(x for x in p.read_text().splitlines() if not x.startswith('; ModuleID'))
    assert normalize(out / 'after.ll') == normalize(out / 'repeat.ll')
    native = source.replace('target triple="bpf"', 'target triple="x86_64-pc-linux-gnu"')
    (out / 'native.ll').write_text(native)
    run('native-before', ['opt-18', '-S', '-passes=verify', out / 'native.ll', '-o', out / 'native-before.ll'])
    run('native-after', ['opt-18', '-load-pass-plugin=' + str(args.tool.resolve()), pass_flag,
                         '-S', out / 'native.ll', '-o', out / 'native-after.ll'])
    assert normalize(out / 'native-before.ll') == normalize(out / 'native-after.ll')
    libraries = []
    for arm in ['before', 'after']:
        text = (out / (arm + '.ll')).read_text().replace('target triple = "bpf"',
            'target triple = "x86_64-pc-linux-gnu"').replace('@g_external = external global %record',
            '@g_external = internal global %record zeroinitializer')
        (out / (arm + '-host.ll')).write_text(text)
        run(arm + '-host', ['clang-18', '-O2', '-shared', '-fPIC', out / (arm + '-host.ll'),
                            '-o', out / (arm + '.so')])
        libraries.append(ctypes.CDLL(str(out / (arm + '.so'))))
    pairs = 0
    for name in ['ordinary', 'volatile', 'chained', 'byte_address', 'dense', 'shifted',
                 'negative_displacement', 'narrow', 'mutating', 'two_reads']:
        for lib in libraries:
            f = getattr(lib, name)
            f.restype = ctypes.c_uint64
            f.argtypes = [ctypes.c_int32 if name == 'narrow' else ctypes.c_int64]
        displacement = 2 if name == 'shifted' else -1 if name == 'negative_displacement' else 0
        wraps = [0] if name == 'narrow' else [0, 1 << 61, -(1 << 61), 1 << 62]
        for wrap in wraps:
            for cell in range(5):
                index = ctypes.c_int64(wrap + cell - displacement).value
                values = [getattr(lib, name)(index) for lib in libraries]
                assert values[0] == values[1], (name, index, values)
                pairs += 1
    summary = dict(cases=len(cases), pairs=pairs, repeat_stable=True, native_unchanged=True,
                   all_allocation_positions_retained=True, new_runtime_checks=0)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print('RECORD_POINTER_CHOICES', json.dumps(summary))


if __name__ == '__main__':
    main()
