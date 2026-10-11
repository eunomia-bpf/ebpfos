#!/usr/bin/env python3
"""Allocation tails and excluded access domains; host checks are diagnostics."""
import argparse
import ctypes
import json
import re
import subprocess
from pathlib import Path


def run(plugin, out):
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(argv, name):
        result = subprocess.run(list(map(str, argv)), text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (out / (name + '.log')).write_text(result.stdout)
        commands.append(dict(argv=list(map(str, argv)), rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()

    prefix = '''target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
target triple = "bpf"
%cell = type { i64, i64 }
%wrapped = type { i64, { [1 x { i64 }] } }
%storage = type { [3 x %cell], i64, i64 }
@late = internal global { i64, [3 x i64], i64 } { i64 5, [3 x i64] [i64 17, i64 31, i64 47], i64 79 }
@record = internal global %storage { [3 x %cell] [%cell { i64 1, i64 17 }, %cell { i64 2, i64 31 }, %cell { i64 3, i64 47 }], i64 4, i64 79 }
@g_wrapper = internal global { [3 x %wrapped], i64, i64 } { [3 x %wrapped] [%wrapped { i64 1, { [1 x { i64 }] } { [1 x { i64 }] [{ i64 } { i64 17 }] } }, %wrapped { i64 2, { [1 x { i64 }] } { [1 x { i64 }] [{ i64 } { i64 31 }] } }, %wrapped { i64 3, { [1 x { i64 }] } { [1 x { i64 }] [{ i64 } { i64 47 }] } }], i64 4, i64 79 }
@g_short_tail = internal global { [3 x %cell], i64 } zeroinitializer
@g_weak = weak global %storage zeroinitializer
@g_external = external global %storage
@g_tls = internal thread_local global %storage zeroinitializer
@g_percpu = internal global %storage zeroinitializer, section ".data..percpu"
'''
    narrow = '%index = zext i32 %i to i64\n'
    address = '%p = getelementptr [3 x %cell], ptr @record, i64 0, i64 %index, i32 1\n'
    read = '%v = load volatile i64, ptr %p, align 8\nret i64 %v'
    cases = {
        'prefix_view': ('i32 %i', narrow + address + read, 4),
        'record_view': ('i32 %i', narrow + address.replace('[3 x %cell]', '%storage').replace('i64 0, i64 %index', 'i64 0, i32 0, i64 %index') + read, 4),
        'larger_view': ('i32 %i', narrow + address.replace('[3 x %cell]', '[9 x %cell]') + read, 4),
        'short_tail': ('i32 %i', narrow + address.replace('@record', '@g_short_tail') + read, 3),
        'wrapper': ('i32 %i', narrow + address.replace('%cell', '%wrapped').replace('@record', '@g_wrapper') + read, 4),
        'inbounds_wide': ('i64 %index', address.replace('getelementptr ', 'getelementptr inbounds ') + read, 4),
        'wrapping_wide': ('i64 %index', address + read, 0),
        'bounded': ('i32 %i', '%small = and i32 %i, 3\n' + narrow.replace('%i to', '%small to') + address + read, 0),
        'store': ('i32 %i', narrow + address + 'store i64 5, ptr %p\nret i64 0', 0),
        'rmw': ('i32 %i', narrow + address + '%v = load i64, ptr %p\nstore i64 %v, ptr %p\nret i64 %v', 0),
        'atomic': ('i32 %i', narrow + address + read.replace('load volatile', 'load atomic').replace(', align 8', ' monotonic, align 8'), 0),
        'partial': ('i32 %i', narrow + address + '%v = load i32, ptr %p\n%w = zext i32 %v to i64\nret i64 %w', 0),
        'vector': ('i32 %i', narrow + address + '%v = load <2 x i32>, ptr %p\n%w = bitcast <2 x i32> %v to i64\nret i64 %w', 0),
        'pointer': ('i32 %i', narrow + address + '%v = load ptr, ptr %p\n%w = ptrtoint ptr %v to i64\nret i64 %w', 0),
        'escape': ('i32 %i', narrow + address + '%w = ptrtoint ptr %p to i64\nret i64 %w', 0),
        'further_address': ('i32 %i', narrow + address + '%q = getelementptr i64, ptr %p, i64 1\n%v = load i64, ptr %q\nret i64 %v', 0),
        'two_terms': ('i32 %i, i32 %j', narrow + '%other = zext i32 %j to i64\n' + address.replace('i64 0, i64 %index', 'i64 %other, i64 %index') + read, 0),
        'crossing_field': ('i32 %i', narrow + address.replace('i64 0,', 'i64 1,') + read, 1),
    }
    late = '%p = getelementptr { i64, [3 x i64], i64 }, ptr @late, i64 0, i32 1, i64 %index\n'
    cases['late_unsigned'] = ('i32 %i', narrow + late + read, 4)
    cases['late_signed'] = ('i32 %i', narrow.replace('zext', 'sext') + late + read, 0)
    cases['late_inbounds_signed'] = ('i64 %index', late.replace('getelementptr ', 'getelementptr inbounds ') + read, 0)
    for order in ('monotonic', 'acq_rel', 'seq_cst'):
        cases['atomic_' + order] = ('i32 %i, i64 %bits', narrow + late +
            '%v = atomicrmw volatile add ptr %p, i64 %bits ' + order + ', align 8\nret i64 %v', 4)
    cases['atomic_partial'] = ('i32 %i', narrow + late + '%v = atomicrmw add ptr %p, i32 5 monotonic\n%w = zext i32 %v to i64\nret i64 %w', 0)
    for name in ('weak', 'external', 'tls', 'percpu'):
        cases[name] = ('i32 %i', narrow + address.replace('@record', '@g_' + name) + read, 0)
    source = prefix + '\n'.join('define i64 @' + name + '(' + args + ') {\n' + body + '\n}'
                                for name, (args, body, _) in cases.items())
    (out / 'controls.ll').write_text(source)
    passes = '-passes=function(ebpfos-constant-pointer-offsets),verify'
    command(['opt-18', '-load-pass-plugin=' + str(plugin), passes, '-S', out / 'controls.ll', '-o', out / 'lowered.ll'], 'lower')
    lowered = (out / 'lowered.ll').read_text()
    for name, (_, _, count) in cases.items():
        body = lowered.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
        actual = re.findall(r'= urem i64 [^,]+, (\d+)', body)
        assert actual == ([str(count)] if count else []), (name, actual, count)
        if name in ('atomic_monotonic', 'atomic_acq_rel', 'atomic_seq_cst'):
            order = name.removeprefix('atomic_')
            assert 'atomicrmw volatile add ptr %p, i64 %bits ' + order + ', align 8' in body
    command(['opt-18', '-load-pass-plugin=' + str(plugin), passes, '-S', out / 'lowered.ll', '-o', out / 'repeated.ll'], 'repeat')
    normalize = lambda text: '\n'.join(line for line in text.splitlines() if not line.startswith('; ModuleID'))
    assert normalize(lowered) == normalize((out / 'repeated.ll').read_text())
    native = source.replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"')
    (out / 'native.ll').write_text(native)
    command(['opt-18', '-passes=verify', '-S', out / 'native.ll', '-o', out / 'native-before.ll'], 'native-format')
    command(['opt-18', '-load-pass-plugin=' + str(plugin), passes, '-S', out / 'native.ll', '-o', out / 'native-after.ll'], 'native-pass')
    assert normalize((out / 'native-before.ll').read_text()) == normalize((out / 'native-after.ll').read_text())
    libraries = []
    for variant, text in [('before', source), ('after', lowered)]:
        text = text.replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"').replace('@g_external = external global %storage', '@g_external = internal global %storage zeroinitializer')
        (out / (variant + '.ll')).write_text(text)
        command(['clang-18', '-O2', '-shared', '-fPIC', out / (variant + '.ll'), '-o', out / (variant + '.so')], variant)
        libraries.append(ctypes.CDLL(str((out / (variant + '.so')).resolve())))
    pairs = 0
    for name in ('prefix_view', 'record_view', 'larger_view', 'wrapper', 'inbounds_wide', 'wrapping_wide'):
        for lib in libraries:
            getattr(lib, name).restype = ctypes.c_uint64
            getattr(lib, name).argtypes = [ctypes.c_uint64 if name.endswith('wide') else ctypes.c_uint32]
        offsets = (0, 1 << 60, 1 << 61, -(1 << 60)) if name == 'wrapping_wide' else (0,)
        for offset in offsets:
            for index, value in enumerate((17, 31, 47, 79)):
                observed = [getattr(lib, name)(offset + index) for lib in libraries]
                assert observed == [value, value], (name, offset, index, observed)
                pairs += 1
    for name in ('late_signed', 'late_inbounds_signed', 'late_unsigned'):
        for lib in libraries:
            getattr(lib, name).restype = ctypes.c_uint64
            getattr(lib, name).argtypes = [ctypes.c_int64 if name == 'late_inbounds_signed' else ctypes.c_int32]
        for index in range(-1 if name != 'late_unsigned' else 0, 4):
            observed = [getattr(lib, name)(index) for lib in libraries]
            assert observed == [({-1: 5, 0: 17, 1: 31, 2: 47, 3: 79}[index])] * 2
            pairs += 1
    for name in ('atomic_monotonic', 'atomic_acq_rel', 'atomic_seq_cst'):
        for lib in libraries:
            getattr(lib, name).restype = ctypes.c_uint64
            getattr(lib, name).argtypes = [ctypes.c_uint32, ctypes.c_uint64]
        for index in range(4):
            for bits in (0, 1, 0xffffffffffffffff, 0x8000000000000001):
                before, after = [getattr(lib, name)(index, bits) for lib in libraries]
                assert before == after, (name, index, bits, before, after)
                pairs += 1
    summary = dict(pairs=pairs, supported=sum(bool(c[2]) for c in cases.values()), excluded=sum(not c[2] for c in cases.values()), tail_value=79, repeat_stable=True, native_unchanged=True)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run(args.plugin.resolve(), args.out)
