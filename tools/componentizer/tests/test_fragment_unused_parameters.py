#!/usr/bin/env python3
"""Recover eliminated ordinary parameters beside complete record fragments."""
import argparse
import csv
import ctypes
import json
import random
import re
import subprocess
from pathlib import Path

from test_scalar_register_records import prototypes
from test_elf_types import sections

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'baseline', 'units', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, mismatch=False):
        argv = list(map(str, argv)); p = subprocess.run(argv, capture_output=True, text=True)
        (out / (label + '.log')).write_text(p.stdout + p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if mismatch:
            assert p.returncode and 'component unit source type mismatch: v_fragment_mix' in p.stderr
        else:
            p.check_returncode()
        return p.stdout

    source = out / 'source.c'
    source.write_text('#define SCALAR_FRAGMENT_CONTROL\n#include "' +
                      str(HERE.parent / 'idioms/fixtures/scalar_arg_packets.c') + '"\n')
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', out / 'source.bc'])
    original = run('original-ir', ['llvm-dis-18', out / 'source.bc', '-o', '-'])
    lower = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-abi-debug,verify']
    for name, plugin in [('before', a.baseline), ('after', a.plugin)]:
        run(name, ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(plugin.resolve()),
                   '-passes=ebpfos-abi-debug,verify', out / 'source.bc', '-o', out / (name + '.bc')])
        run(name + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                              out / (name + '.bc'), '-o', out / (name + '.o')])
    before, after = [sections((out / (name + '.o')).read_bytes())[1] for name in ('before', 'after')]
    assert all(data == after[name][1] for name, (header, data) in before.items() if header[2] & 4)
    kinds = {name: prototypes(out / (name + '.o'))['v_fragment_mix'] for name in ('before', 'after')}
    assert kinds == dict(before=[1, 1, 4], after=[1, 1, 2, 1]), kinds
    run('repeat', [*lower, out / 'after.bc', '-o', out / 'twice.bc'])
    assert (out / 'after.bc').read_bytes() == (out / 'twice.bc').read_bytes()
    run('native-pass', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-abi-debug,verify', out / 'source.bc', '-o', out / 'native-pass.bc'])
    run('native-baseline', ['opt-18', '-passes=verify', out / 'source.bc', '-o', out / 'native-baseline.bc'])
    assert (out / 'native-baseline.bc').read_bytes() == (out / 'native-pass.bc').read_bytes()
    marker = re.search(r'!(\d+) = !DILocalVariable\(name: "ignored", arg: 2,[^\n]*', original)
    assert marker
    binding = re.search(r'^.*@llvm.dbg.value\(metadata i64 poison, metadata !' + marker[1] + r',.*$',
                        original, re.MULTILINE)
    assert binding
    scope = re.search(r'@v_fragment_mix\([^\n]*!dbg !(\d+)', original)[1]
    lead = re.search(r'!(\d+) = !DILocalVariable\(name: "lead", arg: 1, scope: !' + scope, original)[1]
    control_body = re.search(r'(define [^\n]*@v_fragment_mix[^\n]*\{\n)(.*?)(\n\})', original, re.DOTALL)
    assert control_body
    negatives = {
        'missing_marker': original.replace(binding[0], ''),
        'constant_marker': original.replace(binding[0], binding[0].replace('i64 poison', 'i64 0')),
        'live_slot': original.replace(control_body[1], control_body[1] + '  %live_ignored = add i64 %1, 0\n'),
        'reordered_anchor': original.replace('metadata i64 %0, metadata !' + lead + ',',
                                             'metadata i64 %1, metadata !' + lead + ','),
        'partial_fragment': original.replace('DW_OP_LLVM_fragment, 64, 64', 'DW_OP_LLVM_fragment, 64, 32'),
        'annotated_marker': original.replace(marker[0], marker[0][:-1] + ', annotations: !9999)') +
                            '\n!9999 = !{!9998}\n!9998 = !{!"btf_decl_tag", !"keep"}\n',
    }
    for name, text in negatives.items():
        assert text != original, name
        path = out / (name + '.ll'); path.write_text(text)
        run(name, [*lower, path, '-o', out / (name + '.bc')])
        assert 'fragment_value_abi v_fragment_mix' not in (out / (name + '.log')).read_text(), name
    # Pointer formals use their original source type too; recovery describes
    # an unused register without introducing a pointer contract or operation.
    pointer = out / 'pointer.c'
    pointer.write_text('typedef unsigned long long word; struct view { const word *p; word n; };\n'
        'word pointer_hole(word lead, const word *ignored, struct view v) { return lead+v.n+(v.p?*v.p:0); }\n'
        'word first_hole(word ignored, struct view v, word lead) { return lead+v.n+(v.p?*v.p:0); }\n'
        'word last_hole(struct view v, word lead, word ignored) { return lead+v.n+(v.p?*v.p:0); }\n'
        'word two_holes(word ignored, struct view v, word other, word lead) { return lead+v.n+(v.p?*v.p:0); }\n')
    run('pointer-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', pointer, '-o', out / 'pointer.bc'])
    run('pointer', [*lower, out / 'pointer.bc', '-o', out / 'pointer-fixed.bc'])
    assert 'fragment_value_abi pointer_hole arguments=4' in (out / 'pointer.log').read_text()
    for name, count in [('first_hole', 4), ('last_hole', 4), ('two_holes', 5)]:
        assert f'fragment_value_abi {name} arguments={count}' in (out / 'pointer.log').read_text()
    libraries = []
    for name, bitcode in [('native', out / 'source.bc'), ('lowered', out / 'after.bc')]:
        ir = run(name + '-ir', ['llvm-dis-18', bitcode, '-o', '-'])
        ir = re.sub(r'target datalayout = .*\n', '', ir).replace('target triple = "bpf"',
                                                               'target triple = "x86_64-pc-linux-gnu"')
        path = out / (name + '.ll'); path.write_text(ir)
        run(name + '-library', ['clang-18', '-O2', '-shared', '-fPIC', path, '-o', out / (name + '.so')])
        libraries.append(ctypes.CDLL(str(out / (name + '.so'))))
    class Input(ctypes.Structure):
        _fields_ = [('words', ctypes.c_uint64 * 5), ('result', ctypes.c_uint64)]
    rng = random.Random(1071433)
    for _ in range(1024):
        words = [rng.getrandbits(64) for _ in range(5)]; outputs = []
        for library in libraries:
            data = Input((ctypes.c_uint64 * 5)(*words), 0)
            library.__v_scalar_driver(ctypes.byref(data)); outputs.append(bytes(data))
        assert outputs[0] == outputs[1]
    # Keep the logical signature when linking separately extracted functions,
    # with one explicit definition of the control's shared state.
    run('extract', [a.units.resolve(), '--input', out / 'source.bc', '--out', out / 'units'])
    with (out / 'units/functions-0.tsv').open() as file:
        units = list(csv.DictReader(file, delimiter='\t'))
    members = out / 'members'; members.write_text('\n'.join(row['function'] for row in units) + '\n')
    table = ['function\tunit']
    for row in units:
        fixed = out / ('unit-' + row['id'] + '.bc')
        run('unit-' + row['id'], [*lower, out / 'units' / (row['id'] + '.bc'), '-o', fixed])
        if row['function'] != 'v_fragment_configure':
            ir = run('state-ir-' + row['id'], ['llvm-dis-18', fixed, '-o', '-'])
            ir = re.sub(r'^@fragment_state = .*$', '@fragment_state = external global i64, align 8',
                        ir, flags=re.MULTILINE)
            bound = out / ('unit-' + row['id'] + '.ll'); bound.write_text(ir)
            run('state-bind-' + row['id'], ['opt-18', '-passes=verify', bound, '-o', fixed])
        table.append(row['function'] + '\t' + str(fixed))
    unit_table = out / 'units.tsv'; unit_table.write_text('\n'.join(table) + '\n')
    run('link', [a.linker.resolve(), '--members', members, '--units', unit_table,
                 '--out', out / 'linked.bc', '--graph', out / 'graph.tsv'])
    wrong = out / 'wrong.c'
    wrong.write_text('typedef unsigned long long u64; struct fragment_view { const u64 *other; u64 bias; };\n'
        'u64 v_fragment_mix(u64 lead, u64 ignored, struct fragment_view v) { return lead+v.bias+(v.other?*v.other:0); }\n')
    run('wrong-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', wrong, '-o', out / 'wrong.bc'])
    run('wrong-lower', [*lower, out / 'wrong.bc', '-o', out / 'wrong-fixed.bc'])
    wrong_table = out / 'wrong.tsv'
    wrong_table.write_text('\n'.join('v_fragment_mix\t' + str(out / 'wrong-fixed.bc')
        if line.startswith('v_fragment_mix\t') else line for line in table) + '\n')
    run('wrong-link', [a.linker.resolve(), '--members', members, '--units', wrong_table,
        '--out', out / 'wrong-linked.bc', '--graph', out / 'wrong-graph.tsv'], mismatch=True)
    summary = dict(host_pairs=1024, differences=0, unchanged_executable_sections=True,
        physical_register_kinds=kinds, exclusions=len(negatives), unused_pointer_source_type=True,
        first_last_and_multiple_holes=True,
        idempotent=True, native_unchanged=True, extracted_linking=True,
        incompatible_logical_record_rejected=True, stock_admission_claim=False)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
