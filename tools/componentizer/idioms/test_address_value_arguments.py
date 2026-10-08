#!/usr/bin/env python3
"""Numeric-only/unused pointer arguments and extracted ABI; WK owns admission."""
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

    def run(label, argv, fail=False):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append({'argv': argv, 'rc': r.returncode, 'label': label})
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if fail:
            assert r.returncode and 'component unit source type mismatch: root' in r.stderr
        else:
            r.check_returncode()
        return r.stdout

    def source(name, body, extra='', attributes='', signature=None, tag=''):
        p = a.out / (name + '.ll')
        p.write_text('''target triple = "bpf"
target datalayout = "e-p:64:64-i64:64-n32:64"
define i64 @root(ptr FIRST %a, ptr %b, ptr %c, ptr %d, ptr %e, i64 %n) FN !dbg !4 {
BODY
}
EXTRA
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!8}
!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, producer: "control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "control", directory: ".")
!2 = !DIBasicType(name: "word", size: 64, encoding: DW_ATE_unsigned)
!3 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !2, size: 64 ANNOTATION)
!4 = distinct !DISubprogram(name: "root", scope: !1, file: !1, line: 1, type: !5, spFlags: DISPFlagDefinition, unit: !0)
!5 = !DISubroutineType(types: !6)
!6 = !{!2, SIGNATURE}
!7 = !{!9}
!8 = !{i32 2, !"Debug Info Version", i32 3}
!9 = !{!"btf_decl_tag", !"arg:untrusted"}
!14 = !DILocation(line: 1, column: 1, scope: !4)
'''.replace('FIRST', attributes).replace('FN', '')
            .replace('BODY', '\n'.join(line + ', !dbg !14' for line in
                ('%keep_b = load volatile i64, ptr %b\n %keep_c = load volatile i64, ptr %c\n'
                 ' %keep_d = load volatile i64, ptr %d\n %keep_e = load volatile i64, ptr %e\n' + body).splitlines()))
            .replace('EXTRA', extra).replace('SIGNATURE', signature or '!3, !3, !3, !3, !3, !2')
            .replace('ANNOTATION', tag))
        return p

    plain = '%x = ptrtoint ptr %a to i64\n %r = add i64 %x, %n\n ret i64 %r'
    cases = [
        ('word', plain, '', '', None, '', True),
        ('narrow', '%x = ptrtoint ptr %a to i8\n %z = zext i8 %x to i64\n ret i64 %z', '', '', None, '', True),
        ('observe-call', '%x = ptrtoint ptr %a to i64\n %r = call i64 @observer(i64 %x)\n ret i64 %r', 'declare i64 @observer(i64)', '', None, '', True),
        ('unused', 'ret i64 %n', '', '', None, '', True),
        ('unused-nonnull', 'ret i64 %n', '', 'nonnull', None, '', True),
        ('unused-local-tag', 'call void @llvm.dbg.value(metadata ptr %a, metadata !10, metadata !DIExpression())\n ret i64 %n', '''
declare void @llvm.dbg.value(metadata, metadata, metadata)
!10 = !DILocalVariable(name: "a", arg: 1, scope: !4, file: !1, line: 1, type: !3, annotations: !7)
''', '', None, '', True),
        ('observed-local-tag', 'call void @llvm.dbg.value(metadata ptr %a, metadata !10, metadata !DIExpression())\n' + plain, '''
declare void @llvm.dbg.value(metadata, metadata, metadata)
!10 = !DILocalVariable(name: "a", arg: 1, scope: !4, file: !1, line: 1, type: !3, annotations: !7)
''', '', None, '', False),
        ('unused-escaped', 'ret i64 %n', '@held = global ptr @root', '', None, '', False),
        ('unused-musttail', '%r = musttail call i64 @tail_target(ptr null, ptr %b, ptr %c, ptr %d, ptr %e, i64 %n)\n ret i64 %r',
         'declare i64 @tail_target(ptr, ptr, ptr, ptr, ptr, i64)', '', None, '', False),
        ('unused-call', 'ret i64 %n', '''
declare ptr @effect()
define i64 @caller(i64 %n, ptr %memory) {
 %p = call ptr @effect()
 %r = call i64 @root(ptr nonnull %p, ptr %memory, ptr %memory, ptr %memory, ptr %memory, i64 %n)
 ret i64 %r
}
''', '', None, '', True),
        ('load', '%x = load i64, ptr %a\n ret i64 %x', '', '', None, '', False),
        ('store', 'store i64 %n, ptr %a\n ret i64 %n', '', '', None, '', False),
        ('forward', '%x = call i64 @observer(ptr %a)\n ret i64 %x', 'declare i64 @observer(ptr)', '', None, '', False),
        ('pointer-test', '%x = ptrtoint ptr %a to i64\n %p = icmp eq ptr %a, null\n %r = select i1 %p, i64 0, i64 %x\n ret i64 %r', '', '', None, '', False),
        ('gep', '%p = getelementptr i8, ptr %a, i64 1\n %x = ptrtoint ptr %p to i64\n ret i64 %x', '', '', None, '', False),
        ('escaped', plain, '@held = global ptr @root', '', None, '', False),
        ('aliased', plain, '@held = alias i64 (ptr, ptr, ptr, ptr, ptr, i64), ptr @root', '', None, '', False),
        ('nonnull', plain, '', 'nonnull', None, '', False),
        ('byval', plain, '', 'byval(i64)', None, '', False),
        ('tagged', plain, '', '', None, ', annotations: !7', False),
        ('wrong-source', plain, '', '', '!2, !3, !3, !3, !3, !2', '', False),
    ]
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-scalar-arg-packets,verify']
    for name, body, extra, attributes, signature, tag, expected in cases:
        p = source(name, body, extra, attributes, signature, tag)
        output = a.out / (name + '.bc')
        run(name, [*opt, p, '-o', output])
        text = run(name + '-ir', ['llvm-dis-18', output, '-o', '-'])
        assert ('__ebpfos_address_bits' in text or '__ebpfos_unused_argument' in text) == expected, name
        if expected:
            assert 'ebpfos.source.value-abi' in text
            run(name + '-repeat', [*opt, output, '-o', a.out / (name + '-twice.bc')])
            twice = run(name + '-twice-ir', ['llvm-dis-18', a.out / (name + '-twice.bc'), '-o', '-'])
            assert text.splitlines()[1:] == twice.splitlines()[1:]
            if name.startswith('unused'):
                assert '__ebpfos_unused_argument' in text and 'ptrtoint' not in text
            if name == 'unused-call':
                assert 'call ptr @effect()' in text and 'store i64 0,' in text
        else:
            run(name + '-before', ['opt-18', '-passes=verify', p, '-o', a.out / (name + '-before.bc')])
            assert output.read_bytes() == (a.out / (name + '-before.bc')).read_bytes(), name
    # Callback tables retain their C function prototype during preparation.
    # The descriptor crosses extraction and is consumed on the exported body.
    prepared = a.out / 'escaped-prepared'
    run('escaped-prepare', [a.units.resolve(), '--input', a.out / 'escaped.ll',
        '--out', prepared, '--prepare'])
    text = run('escaped-prepared-ir', ['llvm-dis-18', prepared / 'linked.bc', '-o', '-'])
    prototype = next(line for line in text.splitlines() if line.startswith('define'))
    assert prototype.count('ptr ') == 5 and '"ebpfos.address.value"="i64"' in prototype
    assert '@held = global ptr @root' in text and '__ebpfos_address_bits' not in text
    # Extract the scalarized callable and its caller separately. The real
    # linker must still distinguish different source pointer record identities
    # after both physical signatures have the same integer slot.
    tables = {}
    for name, record, body in [('good', 'record_a', plain), ('bad', 'record_b', plain),
                               ('unused-good', 'record_a', 'ret i64 %n'),
                               ('unused-bad', 'record_b', 'ret i64 %n')]:
        p = source(name + '-link', body, '''
define i64 @caller(i64 %n) {
 %p = inttoptr i64 %n to ptr
 %r = call i64 @root(ptr %p, ptr null, ptr null, ptr null, ptr null, i64 %n)
 ret i64 %r
}
!10 = !DICompositeType(tag: DW_TAG_structure_type, name: "RECORD", file: !1, size: 64, elements: !11)
!11 = !{!12}
!12 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !10, file: !1, baseType: !2, size: 64)
!13 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !10, size: 64)
'''.replace('RECORD', record), signature='!13, !3, !3, !3, !3, !2')
        prepared = a.out / (name + '-prepared')
        run(name + '-prepare', [a.units.resolve(), '--input', p, '--out', prepared, '--prepare'])
        units = a.out / (name + '-units')
        run(name + '-extract', [a.units.resolve(), '--input', prepared / 'linked.bc', '--out', units])
        rows = list(csv.DictReader((units / 'functions-0.tsv').open(), delimiter='\t'))
        tables[name] = {row['function']: (units / (row['id'] + '.bc')).resolve() for row in rows}
        text = run(name + '-caller-ir', ['llvm-dis-18', tables[name]['caller'], '-o', '-'])
        assert text.count('ebpfos.source.value-abi') == 1 and 'declare !dbg' in text
        for function, original in list(tables[name].items()):
            lowered = a.out / (name + '-' + function + '-lowered.bc')
            run(name + '-' + function + '-lower', [*opt, original, '-o', lowered])
            tables[name][function] = lowered.resolve()
    (a.out / 'members').write_text('caller\nroot\n')
    for name in ('good', 'bad', 'unused-good', 'unused-bad'):
        caller = 'unused-good' if name.startswith('unused-') else 'good'
        table = a.out / (name + '-table.tsv')
        table.write_text('function\tunit\ncaller\t' + str(tables[caller]['caller']) +
                         '\nroot\t' + str(tables[name]['root']) + '\n')
        run(name + '-link', [a.linker.resolve(), '--units', table.resolve(),
            '--members', (a.out / 'members').resolve(), '--out', (a.out / (name + '-linked.bc')).resolve(),
            '--graph', (a.out / (name + '-graph.tsv')).resolve()], fail=name.endswith('bad'))
    summary = {'positive_cases': 7, 'excluded_cases': 14, 'idempotent': True,
               'extracted_logical_abi_preserved': True, 'linker_refuses_pointer_record_mismatch': True,
               'callback_table_source_prototype_preserved': True,
               'unused_argument_linker_refuses_pointer_record_mismatch': True,
               'unused_call_preserves_operand_effects': True,
               'stock_admission_claim': False}
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
