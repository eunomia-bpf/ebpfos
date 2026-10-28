"""Exact linker aliases keep one mutable object across extraction and O2."""

import re
import argparse

import ctypes

import json

from pathlib import Path

import subprocess

commands = []

def run(label, argv):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, text=True)
    (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
    commands.append(dict(label=label, argv=argv, rc=result.returncode))
    (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    result.check_returncode()
    return result.stdout

assignments = [
    ('visible', 'backing'), ('chain', 'visible'), ('wrong_width', 'different'),
    ('expression', 'backing + 8'), ('address_literal', '0x12345678'),
    ('ambiguous', 'backing'), ('ambiguous', 'available'),
    ('missing_target', 'not_defined'), ('cycle_a', 'cycle_b'), ('cycle_b', 'cycle_a'),
    ('tls_alias', 'tls_storage'), ('cpu_alias', 'cpu_storage'),
    ('mutable_alias', 'constant_storage'), ('defined_alias', 'backing'),
    ('weak_alias', 'weak_storage')]

exclusions = ['wrong_width', 'expression', 'address_literal', 'ambiguous',
    'missing_target', 'cycle_a', 'cycle_b', 'tls_alias', 'cpu_alias',
    'mutable_alias', 'defined_alias', 'nonzero_size', 'bad_columns',
    'unknown_expression', 'weak_alias']

libraries = []

pairs = 0


def main():
    global a, aliases, bitcode, fixed, lib, mapfile, name, p, pairs, source, target, text, unit, value
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--units', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    source = a.out / 'source.ll'
    source.write_text('''target triple = "x86_64-pc-linux-gnu"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
@backing = global i64 17, align 8
@visible = external global i64, align 8
@chain = external global i64, align 8
@different = global i32 3
@wrong_width = external global i64
@expression = external global i64
@address_literal = external global i64
@ambiguous = external global i64
@missing_target = external global i64
@available = global i64 2
@cycle_a = external global i64
@cycle_b = external global i64
@tls_storage = thread_local global i64 0
@tls_alias = external global i64
@cpu_storage = global i64 0, section ".data..percpu"
@cpu_alias = external global i64
@constant_storage = constant i64 1
@mutable_alias = external global i64
@defined_alias = global i64 7
@nonzero_size = external global i64
@bad_columns = external global i64
@unknown_expression = external global i64
@weak_storage = weak global i64 1
@weak_alias = external global i64

define i64 @observe() {
  %a = load volatile i64, ptr @visible, align 8
  %b = load volatile i64, ptr @chain, align 8
  %v = add i64 %a, %b
  ret i64 %v
}
define void @publish(i64 %v) {
  store volatile i64 %v, ptr @backing, align 8
  ret void
}
''')
    mapfile = a.out / 'linker.map'
    mapfile.write_text('VMA LMA Size Align Out In Symbol\n' + ''.join(
        f'0 0 0 1 {name} = {target}\n' for name, target in assignments) +
        '0 0 8 1 nonzero_size = backing\n' +
        'unknown 0 0 1 bad_columns = backing\n' +
        '0 0 0 1 unknown_expression = backing+8\n')
    run('prepare', [a.units.resolve(), '--input', source, '--out', a.out / 'prepared',
                    '--prepare', '--linker-map', mapfile])
    fixed = a.out / 'prepared/linked.bc'
    text = run('prepared-ir', ['llvm-dis-18', fixed, '-o', '-'])
    assert '@visible =' not in text and '@chain =' not in text
    assert text.count('load volatile i64, ptr @backing') == 2
    assert '@backing = global i64 17' in text
    for name in exclusions:
        assert '@' + name + ' =' in text, name
    run('repeat', [a.units.resolve(), '--input', fixed, '--out', a.out / 'repeat',
                   '--prepare', '--linker-map', mapfile])
    assert 'linker_data_alias' not in (a.out / 'repeat.log').read_text()
    for name, bitcode, aliases in [('native', source, ['-Wl,--defsym,visible=backing', '-Wl,--defsym,chain=visible']),
                                 ('fixed', fixed, [])]:
        run(name + '-library', ['clang-18', '-O2', '-shared', '-fPIC', bitcode,
                               *aliases, '-o', a.out / (name + '.so')])
        lib = ctypes.CDLL(str((a.out / (name + '.so')).resolve()))
        lib.publish.argtypes = [ctypes.c_uint64]
        lib.publish.restype = None
        lib.observe.argtypes = []
        lib.observe.restype = ctypes.c_uint64
        libraries.append(lib)
    for value in [0, 1, (1 << 64) - 1, 1 << 63] + list(range(256)):
        for lib in libraries:
            lib.publish(value)
            assert lib.observe() == (2 * value) % (1 << 64)
        pairs += 1
    run('extract', [a.units.resolve(), '--input', fixed, '--out', a.out / 'units', '--select', '0'])
    unit = run('unit-ir', ['llvm-dis-18', a.out / 'units/0.bc', '-o', '-'])
    assert re.search(r'@backing = (?:weak_odr )?global i64 17',unit) and '@visible =' not in unit
    run('unit-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                         a.out / 'units/0.bc', '-o', a.out / 'unit.o'])
    (a.out / 'summary.json').write_text(json.dumps(dict(
        aliases=2, exclusions=exclusions, host_pairs=pairs, differences=0,
        repeat_stable=True, shared_mutable_storage=True), indent=2) + '\n')
    print(f'2 exact aliases; {len(exclusions)} exclusions; {pairs} host pairs; repeat stable')
