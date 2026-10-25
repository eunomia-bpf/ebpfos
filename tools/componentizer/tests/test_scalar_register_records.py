#!/usr/bin/env python3
"""Physical BTF versus logical record ABI; host execution is diagnostic."""
import argparse
import csv
import ctypes
import json
import random
import re
import struct
import subprocess
from pathlib import Path

from test_elf_types import sections, FIXED, VARIABLE

HERE = Path(__file__).resolve().parent


def prototypes(path):
    data = sections(path.read_bytes())[1]['.BTF'][1]
    _, _, _, header, start, size, strings_start, _ = struct.unpack_from('<HBBIIIII', data)
    strings = data[header + strings_start:]
    types = {}
    offset, end, ident = header + start, header + start + size, 1
    while offset < end:
        name, info, target = struct.unpack_from('<III', data, offset)
        kind, count = (info >> 24) & 31, info & 0xffff
        types[ident] = (offset, kind, count, target, strings[name:strings.index(0, name)].decode())
        offset += 12 + FIXED[kind] * (count if kind in VARIABLE else 1)
        ident += 1
    result = {}
    for _, kind, _, target, name in types.values():
        if kind != 12:
            continue
        offset, _, count, _, _ = types[target]
        kinds = []
        for index in range(count):
            _, arg = struct.unpack_from('<II', data, offset + 12 + index * 8)
            while arg and types[arg][1] in (8, 9, 10, 11, 18):
                arg = types[arg][3]
            kinds.append(types[arg][1] if arg else 0)
        result[name] = kinds
    return result


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'baseline', 'units', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, fail=False):
        argv = list(map(str, argv))
        proc = subprocess.run(argv, text=True, capture_output=True)
        (out / (label + '.log')).write_text(proc.stdout + proc.stderr)
        commands.append({'label': label, 'argv': argv, 'rc': proc.returncode})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if fail:
            assert proc.returncode and 'source type mismatch: v_register_mix' in proc.stderr
        else:
            proc.check_returncode()
        return proc.stdout

    fixture = HERE.parent / 'idioms/fixtures/scalar_arg_packets.c'
    source = out / 'source.c'
    source.write_text('#define SCALAR_REGISTER_RECORD_CONTROL\n#include "' + str(fixture) + '"\n')
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', out / 'source.bc'])
    opt = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(args.plugin.resolve()),
           '-passes=ebpfos-abi-debug,verify']
    run('before', ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(args.baseline.resolve()),
                   '-passes=ebpfos-abi-debug,verify', out / 'source.bc', '-o', out / 'before.bc'])
    run('after', [*opt, out / 'source.bc', '-o', out / 'after.bc'])
    run('repeat', [*opt, out / 'after.bc', '-o', out / 'repeated.bc'])
    for variant in ('before', 'after', 'repeated'):
        run(variant + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                                  out / (variant + '.bc'), '-o', out / (variant + '.o')])
    before, after, repeated = [sections((out / (name + '.o')).read_bytes())[1]
                               for name in ('before', 'after', 'repeated')]
    for name, (header, data) in before.items():
        if header[2] & 4:
            assert data == after[name][1] == repeated[name][1], name
    assert after['.BTF'][1] == repeated['.BTF'][1]
    kinds = {variant: prototypes(out / (variant + '.o'))['v_register_mix']
             for variant in ('before', 'after')}
    assert kinds['before'] == [1, 5, 4, 1], kinds
    assert kinds['after'] == [1, 1, 1, 1], kinds
    (out / 'btf-kinds.json').write_text(json.dumps(kinds, indent=2) + '\n')
    libraries = []
    for variant, bitcode in [('native', out / 'source.bc'), ('lowered', out / 'after.bc')]:
        text = run(variant + '-ir', ['llvm-dis-18', bitcode, '-o', '-'])
        text = re.sub(r'target datalayout = .*\n', '', text)
        text = text.replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"')
        ir = out / (variant + '.ll'); ir.write_text(text)
        library = out / (variant + '.so')
        run(variant + '-library', ['clang-18', '-O2', '-shared', '-fPIC', ir, '-o', library])
        libraries.append(ctypes.CDLL(str(library)))

    class Input(ctypes.Structure):
        _fields_ = [('words', ctypes.c_uint64 * 5), ('result', ctypes.c_uint64)]

    rng = random.Random(107104)
    values = [0, 1, 511, 65535, 1 << 32, 1 << 63, (1 << 64) - 1]
    cases = [[x, y, x ^ y, y, x] for x in values for y in values]
    cases += [[rng.getrandbits(64) for _ in range(5)] for _ in range(1024)]
    for words in cases:
        results = []
        for library in libraries:
            data = Input((ctypes.c_uint64 * 5)(*words), 0)
            library.__v_scalar_driver(ctypes.byref(data)); results.append(bytes(data))
        assert results[0] == results[1], words
    run('native-pass', ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
                        '-passes=ebpfos-abi-debug,verify', out / 'source.bc', '-o', out / 'native-pass.bc'])
    assert (out / 'source.bc').read_bytes() == (out / 'native-pass.bc').read_bytes()

    # Scalar physical registers must not erase pointer/float alternatives or
    # annotations; a record with padding still keeps all existing bits.
    exclusions = out / 'exclusions.c'
    exclusions.write_text('''
typedef unsigned long long word;
typedef union { word bits; void *address; } pointer_union;
typedef union { word bits; double value; } float_union;
typedef struct { word bits __attribute__((btf_decl_tag("keep"))); } tagged_record;
typedef struct { unsigned char first; unsigned last; } padded_record;
typedef struct { unsigned flags:3, count:29; } short_fields;
__attribute__((noinline)) word pointer_payload(pointer_union x) { return x.bits; }
__attribute__((noinline)) word float_payload(float_union x) { return x.bits; }
__attribute__((noinline)) word tagged_payload(tagged_record x) { return x.bits; }
__attribute__((noinline)) word padded_payload(padded_record x) { return x.first ^ x.last; }
__attribute__((noinline)) word short_payload(short_fields x) { return x.flags + x.count; }
''')
    run('exclusions-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', exclusions,
                              '-o', out / 'exclusions.bc'])
    run('exclusions', [*opt, out / 'exclusions.bc', '-o', out / 'exclusions-fixed.bc'])
    run('exclusions-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                              out / 'exclusions-fixed.bc', '-o', out / 'exclusions.o'])
    excluded_kinds = prototypes(out / 'exclusions.o')
    assert excluded_kinds['pointer_payload'] == [5]
    assert excluded_kinds['float_payload'] == [5]
    assert excluded_kinds['tagged_payload'] == [4]
    assert excluded_kinds['padded_payload'] == [1]
    assert excluded_kinds['short_payload'] == [1]
    (out / 'exclusions-btf.json').write_text(json.dumps(excluded_kinds, indent=2) + '\n')

    run('extract', [args.units.resolve(), '--input', out / 'source.bc', '--out', out / 'units'])
    with (out / 'units/functions-0.tsv').open() as file:
        units = list(csv.DictReader(file, delimiter='\t'))
    members = out / 'members'; members.write_text('\n'.join(row['function'] for row in units) + '\n')
    table = ['function\tunit']
    for row in units:
        fixed = out / ('unit-' + row['id'] + '.bc')
        run('unit-' + row['id'], [*opt, out / 'units' / (row['id'] + '.bc'), '-o', fixed])
        # Bind this control's shared state to its configure export. Every
        # other extracted unit imports that single definition explicitly.
        if row['function'] != 'v_register_configure':
            ir = run('state-ir-' + row['id'], ['llvm-dis-18', fixed, '-o', '-'])
            ir = re.sub(r'^@record_state = .*$', '@record_state = external global i64, align 8',
                        ir, flags=re.MULTILINE)
            bound = out / ('unit-' + row['id'] + '.ll'); bound.write_text(ir)
            run('state-bind-' + row['id'], ['opt-18', '-passes=verify', bound, '-o', fixed])
        table.append(row['function'] + '\t' + str(fixed))
    matching = out / 'matching.tsv'; matching.write_text('\n'.join(table) + '\n')
    run('matching-link', [args.linker.resolve(), '--members', members, '--units', matching,
                          '--out', out / 'linked.bc', '--graph', out / 'graph.tsv'])
    incompatible = out / 'incompatible.c'
    incompatible.write_text('''
typedef unsigned long long word;
typedef struct { word bits; } scalar_record;
typedef union { word bits; struct { unsigned low, high; } halves; } scalar_union;
typedef struct { word enabled:8, mode:8, page:48; } scalar_fields;
word v_register_mix(scalar_record p, scalar_union v, scalar_fields f, word salt) {
 return p.bits ^ v.bits ^ f.enabled ^ f.mode ^ f.page ^ salt;
}
''')
    run('incompatible-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', incompatible,
                               '-o', out / 'incompatible.bc'])
    run('incompatible-lower', [*opt, out / 'incompatible.bc', '-o', out / 'incompatible-fixed.bc'])
    wrong = out / 'incompatible.tsv'
    wrong.write_text('\n'.join('v_register_mix\t' + str(out / 'incompatible-fixed.bc')
                                if line.startswith('v_register_mix\t') else line for line in table) + '\n')
    run('incompatible-link', [args.linker.resolve(), '--members', members, '--units', wrong,
                              '--out', out / 'wrong.bc', '--graph', out / 'wrong-graph.tsv'], fail=True)
    summary = dict(host_pairs=len(cases), differences=0, unchanged_executable_sections=True,
                   physical_register_kinds=kinds, scalar_records=3, excluded_payloads=3,
                   padding_and_short_bitfields=True, incompatible_bitfields_rejected=True,
                   extracted_linking=True, idempotent_btf=True, native_unchanged=True)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
