#!/usr/bin/env python3
"""Pointer-result register descriptions retain code and logical source types."""
import argparse
import csv
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'units', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, mismatch=False):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(p.stdout + p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if mismatch:
            assert p.returncode and 'component unit source type mismatch: result' in p.stderr
        else:
            p.check_returncode()
        return p.stdout

    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-abi-debug,verify']
    tables = {}
    for name, members in [('good', 'unsigned long word;'),
                          ('bad', 'unsigned long word, extra;')]:
        source = a.out / (name + '.c')
        source.write_text('struct item { ' + members + ' };\n' + '''
__attribute__((noinline)) struct item *result(unsigned long n) {
  return n & 1 ? (struct item *)0 : (struct item *)(0UL - (n % 4095 + 1));
}
unsigned long caller(unsigned long n) { return (unsigned long)result(n); }
''')
        run(name + '-source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                              '-c', source, '-o', a.out / (name + '.bc')])
        run(name + '-describe', [*opt, a.out / (name + '.bc'), '-o', a.out / (name + '-described.bc')])
        run(name + '-instructions', ['llvm-diff-18', a.out / (name + '.bc'),
                                    a.out / (name + '-described.bc')])
        run(name + '-repeat', [*opt, a.out / (name + '-described.bc'), '-o', a.out / (name + '-twice.bc')])
        text = run(name + '-ir', ['llvm-dis-18', a.out / (name + '-described.bc'), '-o', '-'])
        twice = run(name + '-twice-ir', ['llvm-dis-18', a.out / (name + '-twice.bc'), '-o', '-'])
        assert text.splitlines()[1:] == twice.splitlines()[1:]
        assert '__ebpfos_address_result' in text and 'ebpfos.source.value-abi' in text
        prototype = next(line for line in text.splitlines() if line.startswith('define') and '@result(' in line)
        assert 'ptr @result(' in prototype and 'inttoptr' in text
        units = a.out / (name + '-units')
        run(name + '-extract', [a.units.resolve(), '--input', a.out / (name + '-described.bc'), '--out', units])
        rows = list(csv.DictReader((units / 'functions-0.tsv').open(), delimiter='\t'))
        tables[name] = {x['function']: (units / (x['id'] + '.bc')).resolve() for x in rows}
        declaration = run(name + '-declaration', ['llvm-dis-18', tables[name]['caller'], '-o', '-'])
        assert 'ebpfos.source.value-abi' in declaration and 'declare !dbg' in declaration
    (a.out / 'members').write_text('caller\nresult\n')
    for name in ('good', 'bad'):
        table = a.out / (name + '-table.tsv')
        table.write_text('function\tunit\ncaller\t' + str(tables['good']['caller']) +
                         '\nresult\t' + str(tables[name]['result']) + '\n')
        run(name + '-link', [a.linker.resolve(), '--units', table.resolve(),
                            '--members', (a.out / 'members').resolve(),
                            '--out', (a.out / (name + '-linked.bc')).resolve(),
                            '--graph', (a.out / (name + '-graph.tsv')).resolve()], mismatch=name == 'bad')
    # Native descriptions and nonintegral/address-space pointer results retain
    # their producer's contract. No instruction or permission is synthesized.
    run('native-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', a.out / 'good.c',
                          '-o', a.out / 'native.bc'])
    run('native-before', ['opt-18', '-passes=verify', a.out / 'native.bc', '-o', a.out / 'native-before.bc'])
    run('native-after', [*opt, a.out / 'native.bc', '-o', a.out / 'native-after.bc'])
    assert (a.out / 'native-before.bc').read_bytes() == (a.out / 'native-after.bc').read_bytes()
    excluded = a.out / 'nonintegral.ll'
    excluded.write_text('''target triple = "bpf"
target datalayout = "e-p:64:64-p1:64:64-ni:1"
define ptr addrspace(1) @other_space(i64 %n) !dbg !3 { ret ptr addrspace(1) null }
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!8}
!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, producer: "control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "control", directory: ".")
!2 = !DIBasicType(name: "word", size: 64, encoding: DW_ATE_unsigned)
!3 = distinct !DISubprogram(name: "other_space", scope: !1, file: !1, line: 1, type: !4, spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !7)
!4 = !DISubroutineType(types: !5)
!5 = !{!6, !2}
!6 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !2, size: 64, dwarfAddressSpace: 1)
!7 = !{!9}
!8 = !{i32 2, !"Debug Info Version", i32 3}
!9 = !DILocalVariable(name: "n", arg: 1, scope: !3, file: !1, line: 1, type: !2)
''')
    run('nonintegral-before', ['opt-18', '-passes=verify', excluded, '-o', a.out / 'nonintegral-before.bc'])
    run('nonintegral-after', [*opt, excluded, '-o', a.out / 'nonintegral-after.bc'])
    assert (a.out / 'nonintegral-before.bc').read_bytes() == (a.out / 'nonintegral-after.bc').read_bytes()
    summary = dict(executable_instructions_unchanged=True, pointer_values_retained=True,
                   idempotent=True, extracted_return_source_types_retained=True,
                   linker_refuses_different_return_records=True, native_unchanged=True,
                   nonintegral_pointer_result_unchanged=True,
                   stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
