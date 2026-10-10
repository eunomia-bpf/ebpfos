#!/usr/bin/env python3
"""Scalarized record/allocator ABI diagnostics; WK owns image admission."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import random
import re
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'baseline', 'units', 'linker', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); a.out = a.out.resolve(); a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, failure=False):
        argv = list(map(str, argv)); r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            assert r.returncode and ('stack arguments are not supported' in r.stderr or
                                     'too many arguments' in r.stderr), r.stderr
        else:
            r.check_returncode()
        return r.stdout

    opt = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-scalar-arg-packets,verify']
    source = a.out / 'control.c'
    source.write_text('#define SCALAR_RECORD_CONTROL\n#include "' + str(HERE / 'fixtures/scalar_arg_packets.c') + '"\n')
    original, before, fixed, twice = [a.out / (x + '.bc') for x in ('source', 'before', 'fixed', 'twice')]
    # Kernel input uses the native front end's integer-coerced aggregate ABI.
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', original])
    run('baseline', ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.baseline.resolve()),
                     '-passes=ebpfos-scalar-arg-packets,verify', original, '-o', before])
    run('baseline-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', before,
                            '-o', a.out / 'baseline.o'], failure=True)
    run('lower', [*opt, original, '-o', fixed]); run('repeat', [*opt, fixed, '-o', twice])
    assert fixed.read_bytes() == twice.read_bytes()
    ir = run('ir', ['llvm-dis-18', fixed, '-o', '-'])
    header = next(x for x in ir.splitlines() if x.startswith('define') and '@v_record_mix(' in x)
    assert 'ptr nocapture readonly %scalar_tail' in header
    assert '!ebpfos.source.value-abi' in header
    for name in ('scalar_record', 'scalar_union', 'scalar_fields'):
        assert 'name: "' + name + '"' in ir
    assert 'flags: DIFlagBitField' in ir
    run('object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', fixed, '-o', a.out / 'fixed.o'])

    class Input(ctypes.Structure):
        _fields_ = [('arguments', ctypes.c_uint64 * 5), ('result', ctypes.c_uint64)]

    libraries = []
    for label, bc in (('before-native', original), ('after-native', fixed)):
        text = run(label + '-ir', ['llvm-dis-18', bc, '-o', '-'])
        text = re.sub(r'target datalayout = .*\n', '', text)
        text = text.replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"')
        ll = a.out / (label + '.ll'); ll.write_text(text)
        library = a.out / (label + '.so')
        run(label, ['clang-18', '-O0', '-shared', '-fPIC', ll, '-o', library])
        lib = ctypes.CDLL(str(library)); lib.__v_scalar_driver.argtypes = [ctypes.POINTER(Input)]
        libraries.append(lib)
    rng = random.Random(731010)
    values = [0, 1, 255, 256, 511, 65535, 1 << 32, 1 << 63, (1 << 64) - 1]
    inputs = [[x, y, x ^ y, y, x] for x in values for y in values]
    inputs += [[rng.getrandbits(64) for _ in range(5)] for _ in range(1024)]
    for words in inputs:
        observations = []
        for lib in libraries:
            data = Input((ctypes.c_uint64 * 5)(*words), 0)
            lib.__v_scalar_driver(ctypes.byref(data)); observations.append(bytes(data))
        assert observations[0] == observations[1], words

    # Remap both alloc_size factors when late pointers reorder registers;
    # remove the optimization hint when a factor moves into the packet.
    attrs = a.out / 'allocations.ll'
    attrs.write_text('''target triple = "bpf"
define ptr @remapped(i64 %n, i64 %m, ptr %p, i64 %a, i64 %b, i64 %c, ptr %q) #0 { ret ptr %p }
define ptr @in_tail(i64 %a, i64 %b, i64 %c, i64 %d, i64 %n, i64 %e) #1 { ret ptr null }
define ptr @one_factor_in_tail(i64 %a, i64 %b, i64 %c, i64 %d, i64 %n, i64 %e) #2 { ret ptr null }
define ptr @calls(i64 %n, ptr %p) {
 %v = call ptr @remapped(i64 %n, i64 2, ptr %p, i64 3, i64 4, i64 5, ptr %p) #0
 %w = call ptr @in_tail(i64 1, i64 2, i64 3, i64 4, i64 %n, i64 5) #1
 %x = call ptr @one_factor_in_tail(i64 %n, i64 2, i64 3, i64 4, i64 5, i64 6) #2
 ret ptr %v
}
attributes #0 = { allocsize(0,1) }
attributes #1 = { allocsize(4) }
attributes #2 = { allocsize(0,4) }
''')
    run('allocations', [*opt, attrs, '-o', a.out / 'allocations.bc'])
    allocation_ir = run('allocation-ir', ['llvm-dis-18', a.out / 'allocations.bc', '-o', '-'])
    assert allocation_ir.count('allocsize(2,3)') == 2
    assert 'allocsize(4)' not in allocation_ir and 'allocsize(0,4)' not in allocation_ir
    run('allocation-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                               a.out / 'allocations.bc', '-o', a.out / 'allocations.o'])

    # Extraction must preserve the logical records even on a declaration.
    extracted = a.out / 'extracted'
    run('extract', [a.units.resolve(), '--input', original, '--out', extracted])
    with (extracted / 'functions-0.tsv').open() as f:
        rows = {r['function']: r for r in csv.DictReader(f, delimiter='\t')}
    driver = extracted / (rows['__v_scalar_driver']['id'] + '.bc')
    run('driver-lower', [*opt, driver, '-o', a.out / 'driver.bc'])
    driver_ir = run('driver-ir', ['llvm-dis-18', a.out / 'driver.bc', '-o', '-'])
    declaration = next(x for x in driver_ir.splitlines() if x.startswith('declare') and '@v_record_mix(' in x)
    assert 'ptr nocapture readonly' in declaration and '!ebpfos.source.value-abi' in declaration
    for name in ('scalar_record', 'scalar_union', 'scalar_fields'):
        assert 'name: "' + name + '"' in driver_ir

    negative = a.out / 'unsupported.c'
    negative.write_text('''typedef unsigned long long word;
union mixed { word bits; double number; };
struct wide { word a, b; };
struct pointer { void *value; };
word mixed(word a,word b,word c,word d,union mixed v,word e,word f) { return a^b^c^d^v.bits^e^f; }
word wide(word a,word b,word c,word d,struct wide v,word e,word f) { return a^b^c^d^v.a^v.b^e^f; }
word pointer(word a,word b,word c,word d,struct pointer v,word e,word f) { return a^b^c^d^(word)v.value^e^f; }
''')
    run('unsupported-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', negative,
                                '-o', a.out / 'unsupported.bc'])
    run('unsupported-lower', [*opt, a.out / 'unsupported.bc', '-o', a.out / 'unsupported-fixed.bc'])
    unsupported_ir = run('unsupported-ir', ['llvm-dis-18', a.out / 'unsupported-fixed.bc', '-o', '-'])
    for name in ('mixed', 'wide', 'pointer'):
        header = next(x for x in unsupported_ir.splitlines() if x.startswith('define') and '@' + name + '(' in x)
        assert 'scalar_tail' not in header, header

    # Equal machine words must not hide incompatible logical bitfield layouts.
    fake = a.out / 'incompatible.c'
    fake.write_text('''typedef unsigned long long word;
typedef struct { word bits; } scalar_record;
typedef union { word bits; struct { unsigned low,high; } halves; } scalar_union;
typedef struct { word enabled:8,mode:8,page:48; } scalar_fields;
word v_record_mix(word a,word b,word c,word d,scalar_record p,scalar_union v,scalar_fields f) {
 return a^b^c^d^p.bits^v.bits^f.enabled^f.mode^f.page;
}
''')
    run('incompatible-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', fake,
                                '-o', a.out / 'incompatible.bc'])
    run('incompatible-lower', [*opt, a.out / 'incompatible.bc', '-o', a.out / 'incompatible-fixed.bc'])
    callee = extracted / (rows['v_record_mix']['id'] + '.bc')
    run('callee-lower', [*opt, callee, '-o', a.out / 'callee.bc'])
    members = a.out / 'members'; members.write_text('__v_scalar_driver\nv_record_mix\n')
    for name, callee in (('matching', a.out / 'callee.bc'), ('incompatible', a.out / 'incompatible-fixed.bc')):
        table = a.out / (name + '.tsv')
        table.write_text('function\tunit\n__v_scalar_driver\t' + str(a.out / 'driver.bc') +
                         '\nv_record_mix\t' + str(callee) + '\n')
        argv = list(map(str, [a.linker.resolve(), '--members', members, '--units', table,
                             '--out', a.out / (name + '-linked.bc'), '--graph', a.out / (name + '-graph.tsv')]))
        r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (name + '-link.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(label=name + '-link', argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if name == 'matching': r.check_returncode()
        else: assert r.returncode and 'source type mismatch: v_record_mix' in r.stderr

    native_opt = [x for x in opt if x != '-mtriple=bpf']
    run('native', [*native_opt, original, '-o', a.out / 'native.bc'])
    assert original.read_bytes() == (a.out / 'native.bc').read_bytes()
    summary = dict(host_pairs=len(inputs), differences=0, source_records=3,
                   allocation_attribute_cases=3, extracted_record_declaration=True,
                   excluded_record_types=3, incompatible_bitfields_rejected=True,
                   idempotent=True, native_unchanged=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n'); print(json.dumps(summary))


if __name__ == '__main__':
    main()
