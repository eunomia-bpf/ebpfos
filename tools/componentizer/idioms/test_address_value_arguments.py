#!/usr/bin/env python3
"""Address arguments and extracted logical ABI; WK owns admission."""
import argparse
import csv
import json
import re
import resource
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'units', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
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

    def same_ir(left, right):
        # Compare all instructions, attributes and metadata. Bitcode container
        # encodings can differ while their canonical IR is identical.
        atext = run(left.stem + '-canonical', ['llvm-dis-18', left, '-o', '-'])
        btext = run(right.stem + '-canonical', ['llvm-dis-18', right, '-o', '-'])
        return atext.splitlines()[1:] == btext.splitlines()[1:]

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
                ('store volatile i64 %n, ptr %b\n store volatile i64 %n, ptr %c\n'
                 ' store volatile i64 %n, ptr %d\n store volatile i64 %n, ptr %e\n' + body).splitlines()))
            .replace('EXTRA', extra).replace('SIGNATURE', signature or '!3, !3, !3, !3, !3, !2')
            .replace('ANNOTATION', tag))
        return p

    plain = '%x = ptrtoint ptr %a to i64\n %r = add i64 %x, %n\n ret i64 %r'
    slots = '!15 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !3, size: 64)'
    slot_signature = '!15, !15, !3, !3, !3, !2'
    forwarding = slots + '''
declare void @llvm.dbg.value(metadata, metadata, metadata)
define internal i64 @forward(ptr %output, ptr %input) !dbg !20 {
 call void @llvm.dbg.value(metadata ptr %output, metadata !23, metadata !DIExpression()), !dbg !25
 call void @llvm.dbg.value(metadata ptr %input, metadata !24, metadata !DIExpression()), !dbg !25
 %value = load volatile ptr, ptr %input, align 8, !dbg !25
 store ptr %value, ptr %output, align 8, !dbg !25
 ret i64 19, !dbg !25
}
!20 = distinct !DISubprogram(name: "forward", scope: !1, file: !1, line: 1, type: !21, spFlags: DISPFlagDefinition | DISPFlagLocalToUnit, unit: !0)
!21 = !DISubroutineType(types: !22)
!22 = !{!2, !15, !15}
!23 = !DILocalVariable(name: "output", arg: 1, scope: !20, file: !1, line: 1, type: !15)
!24 = !DILocalVariable(name: "input", arg: 2, scope: !20, file: !1, line: 1, type: !15)
!25 = !DILocation(line: 1, column: 1, scope: !20)
'''
    copy_forwarding = forwarding.replace(
        '%value = load volatile ptr, ptr %input, align 8, !dbg !25\n store ptr %value, ptr %output, align 8, !dbg !25',
        'call void @llvm.memcpy.p0.p0.i64(ptr %output, ptr %input, i64 13, i1 false), !dbg !25') + \
        '\ndeclare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)\n'
    cases = [
        ('copy-forwarded', '%r = call i64 @forward(ptr %b, ptr %a)\n ret i64 %r', copy_forwarding, '', slot_signature, '', True),
        ('copy-dynamic', 'call void @llvm.memcpy.p0.p0.i64(ptr %b, ptr %a, i64 %n, i1 false)\n ret i64 %n',
         'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)', '', None, '', True),
        ('copy-fixed', 'call void @llvm.memcpy.p0.p0.i64(ptr align 8 %b, ptr align 8 %a, i64 13, i1 false)\n ret i64 %n',
         'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)', '', None, '', True),
        ('copy-zero', 'call void @llvm.memcpy.p0.p0.i64(ptr %b, ptr %a, i64 0, i1 false)\n ret i64 %n',
         'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)', '', None, '', True),
        ('copy-volatile', 'call void @llvm.memcpy.p0.p0.i64(ptr %b, ptr %a, i64 %n, i1 true)\n ret i64 %n',
         'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)', '', None, '', False),
        ('copy-bundle', 'call void @llvm.memcpy.p0.p0.i64(ptr %b, ptr %a, i64 %n, i1 false) [ "deopt"(i64 %n) ]\n ret i64 %n',
         'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)', '', None, '', False),
        ('copy-destination', 'call void @llvm.memcpy.p0.p0.i64(ptr %a, ptr %b, i64 %n, i1 false)\n ret i64 %n',
         'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)', '', None, '', False),
        ('copy-same-argument', 'call void @llvm.memcpy.p0.p0.i64(ptr %a, ptr %a, i64 %n, i1 false)\n ret i64 %n',
         'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)', '', None, '', False),
        ('copy-derived-destination', '%dst = getelementptr i8, ptr %a, i64 16\n call void @llvm.memcpy.p0.p0.i64(ptr %dst, ptr %a, i64 %n, i1 false)\n ret i64 %n',
         'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)', '', None, '', False),
        ('copy-unknown-use', 'call void @llvm.memcpy.p0.p0.i64(ptr %b, ptr %a, i64 %n, i1 false)\n call void @unknown(ptr %a)\n ret i64 %n',
         'declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)\ndeclare void @unknown(ptr)', '', None, '', False),
        ('copy-move', 'call void @llvm.memmove.p0.p0.i64(ptr %b, ptr %a, i64 %n, i1 false)\n ret i64 %n',
         'declare void @llvm.memmove.p0.p0.i64(ptr, ptr, i64, i1 immarg)', '', None, '', False),
        ('forwarded-pointer', '%r = call i64 @forward(ptr %b, ptr %a)\n ret i64 %r', forwarding, '', slot_signature, '', True),
        ('forwarded-write', '%r = call i64 @forward(ptr %b, ptr %a)\n ret i64 %r', forwarding.replace('ret i64 19, !dbg !25', 'store ptr null, ptr %input, !dbg !25\n ret i64 19, !dbg !25'), '', slot_signature, '', False),
        ('forwarded-atomic', '%r = call i64 @forward(ptr %b, ptr %a)\n ret i64 %r', forwarding.replace('load volatile ptr, ptr %input, align 8', 'load atomic ptr, ptr %input acquire, align 8'), '', slot_signature, '', False),
        ('forwarded-unknown', '%r = call i64 @forward(ptr %b, ptr %a)\n ret i64 %r', forwarding.replace('ret i64 19, !dbg !25', 'call void @unknown(ptr %input), !dbg !25\n ret i64 19, !dbg !25') + '\ndeclare void @unknown(ptr)', '', slot_signature, '', False),
        ('stored-pointer', '%x = load ptr, ptr %a\n store ptr %x, ptr %b\n ret i64 %n', slots, '', slot_signature, '', True),
        ('stored-incoming', 'store ptr %a, ptr %b\n ret i64 %n', slots, '', slot_signature, '', True),
        ('stored-incoming-nonnull-output', 'store ptr %a, ptr %b\n ret i64 %n', slots+'\n!17 = !{!18}\n!18 = !{!"btf_decl_tag", !"arg:nonnull"}', '', slot_signature, '', True),
        ('stored-incoming-nonnull-owned', 'store ptr %a, ptr %b\n ret i64 %n', slots+'\n!17 = !{!18}\n!18 = !{!"btf_decl_tag", !"arg:nonnull"}', '', slot_signature, ', annotations: !7', False),
        ('stored-incoming-dereference', 'store ptr %a, ptr %b\n %x = load i64, ptr %a\n ret i64 %x', slots, '', slot_signature, '', True),
        ('stored-incoming-atomic', 'store atomic ptr %a, ptr %b release, align 8\n ret i64 %n', slots, '', slot_signature, '', False),
        ('stored-incoming-external', 'store ptr %a, ptr @external_slot\n ret i64 %n', slots + '\n@external_slot = global ptr null', '', slot_signature, '', False),
        ('stored-incoming-owned', 'store ptr %a, ptr %b\n ret i64 %n', slots, '', slot_signature, ', annotations: !7', False),
        ('stored-atomic', '%x = load ptr, ptr %a\n store atomic ptr %x, ptr %b release, align 8\n ret i64 %n', slots, '', slot_signature, '', False),
        ('stored-external', '%x = load ptr, ptr %a\n store ptr %x, ptr @external_slot\n ret i64 %n', slots + '\n@external_slot = global ptr null', '', slot_signature, '', False),
        ('stored-partial', '%x = load ptr, ptr %a\n %bits = ptrtoint ptr %x to i64\n %small = trunc i64 %bits to i32\n store i32 %small, ptr %b\n ret i64 %n', slots, '', slot_signature, '', False),
        ('stored-owned', '%x = load ptr, ptr %a\n store ptr %x, ptr %b\n ret i64 %n', slots, '', slot_signature, ', annotations: !7', False),
        ('word', plain, '', '', None, '', True),
        ('narrow', '%x = ptrtoint ptr %a to i8\n %z = zext i8 %x to i64\n ret i64 %z', '', '', None, '', True),
        ('observe-call', '%x = ptrtoint ptr %a to i64\n %r = call i64 @observer(i64 %x)\n ret i64 %r', 'declare i64 @observer(i64)', '', None, '', True),
        ('unused', 'ret i64 %n', '', '', None, '', True),
        ('unused-nonnull', 'ret i64 %n', '', 'nonnull', None, '', True),
        ('unused-inferred-nonnull', 'ret i64 %n', '', '"ebpfos.inferred.nonnull"', None, '', True),
        ('live-inferred-nonnull', plain, '', '"ebpfos.inferred.nonnull"', None, '', False),
        ('unused-address-tag', 'call void @llvm.dbg.value(metadata ptr %a, metadata !10, metadata !DIExpression())\n ret i64 %n', '''
declare void @llvm.dbg.value(metadata, metadata, metadata)
!10 = !DILocalVariable(name: "a", arg: 1, scope: !4, file: !1, line: 1, type: !3, annotations: !11)
!11 = !{!12}
!12 = !{!"btf_decl_tag", !"arg:address"}
''', '', None, '', True),
        ('observed-address-tag', 'call void @llvm.dbg.value(metadata ptr %a, metadata !10, metadata !DIExpression())\n' + plain, '''
declare void @llvm.dbg.value(metadata, metadata, metadata)
!10 = !DILocalVariable(name: "a", arg: 1, scope: !4, file: !1, line: 1, type: !3, annotations: !11)
!11 = !{!12}
!12 = !{!"btf_decl_tag", !"arg:address"}
''', '', None, '', False),
        ('unused-context-tag', 'call void @llvm.dbg.value(metadata ptr %a, metadata !10, metadata !DIExpression())\n ret i64 %n', '''
declare void @llvm.dbg.value(metadata, metadata, metadata)
!10 = !DILocalVariable(name: "a", arg: 1, scope: !4, file: !1, line: 1, type: !3, annotations: !11)
!11 = !{!12}
!12 = !{!"btf_decl_tag", !"arg:ctx"}
''', '', None, '', False),
        ('unused-local-tag', 'call void @llvm.dbg.value(metadata ptr %a, metadata !10, metadata !DIExpression())\n ret i64 %n', '''
declare void @llvm.dbg.value(metadata, metadata, metadata)
!10 = !DILocalVariable(name: "a", arg: 1, scope: !4, file: !1, line: 1, type: !3, annotations: !7)
''', '', None, '', True),
        ('observed-local-tag', 'call void @llvm.dbg.value(metadata ptr %a, metadata !10, metadata !DIExpression())\n' + plain, '''
declare void @llvm.dbg.value(metadata, metadata, metadata)
!10 = !DILocalVariable(name: "a", arg: 1, scope: !4, file: !1, line: 1, type: !3, annotations: !7)
''', '', None, '', True),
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
        ('load', '%x = load i64, ptr %a\n ret i64 %x', '', '', None, '', True),
        ('retained-read-graph', '%x = load volatile i64, ptr %a\n ret i64 %x', '', '"ebpfos.read.graph"="read"', None, '', True),
        ('inferred-read-role', '%x = load i64, ptr %a\n ret i64 %x', '', '"ebpfos.address.value"="read" "ebpfos.typed.object" "ebpfos.inferred.read.object"', None, '', True),
        ('nominal-read-role', '%x = load i64, ptr %a\n ret i64 %x', '', '"ebpfos.address.value"="read" "ebpfos.typed.object"', None, '', False),
        ('retained-graph-write', 'store i64 %n, ptr %a\n ret i64 %n', '', '"ebpfos.read.graph"="read"', None, '', False),
        ('retained-graph-atomic', '%x = load atomic i64, ptr %a seq_cst, align 8\n ret i64 %x', '', '"ebpfos.read.graph"="read"', None, '', False),
        ('retained-graph-escape', '%r = call i64 @unknown(ptr %a)\n ret i64 %r', 'declare i64 @unknown(ptr)', '"ebpfos.read.graph"="read"', None, '', False),
        ('unknown-graph-value', '%x = load i64, ptr %a\n ret i64 %x', '', '"ebpfos.read.graph"="other"', None, '', False),
        ('nonnull-read', '%x = load i64, ptr %a\n ret i64 %x', '', 'nonnull', None, '', True),
        ('volatile-read', '%p = getelementptr i8, ptr %a, i64 %n\n %x = load volatile i8, ptr %p, align 1\n %z = zext i8 %x to i64\n ret i64 %z', '', '', None, '', True),
        ('atomic-read', '%x = load atomic i64, ptr %a seq_cst, align 8\n ret i64 %x', '', '', None, '', False),
        ('pointer-read', '%p = load ptr, ptr %a\n %x = ptrtoint ptr %p to i64\n ret i64 %x', '', '', None, '', True),
        ('pointer-chain', '%p = load volatile ptr, ptr %a\n %v = getelementptr i8, ptr %p, i64 8\n %x = load volatile i64, ptr %v\n ret i64 %x', '', '', None, '', True),
        ('pointer-chain-write', '%p = load ptr, ptr %a\n store i64 %n, ptr %p\n ret i64 %n', '', '', None, '', False),
        ('pointer-chain-escape', '%p = load ptr, ptr %a\n %x = call i64 @observer(ptr %p)\n ret i64 %x', 'declare i64 @observer(ptr)', '', None, '', False),
        ('pointer-chain-atomic', '%p = load ptr, ptr %a\n %x = load atomic i64, ptr %p seq_cst, align 8\n ret i64 %x', '', '', None, '', False),
        ('pointer-chain-store-address', '%p = load ptr, ptr %a\n store ptr %p, ptr %b\n ret i64 %n', '', '', None, '', False),
        ('read-escape', '%x = load i64, ptr %a\n %z = call i64 @observer(ptr %a)\n ret i64 %x', 'declare i64 @observer(ptr)', '', None, '', False),
        ('store', 'store i64 %n, ptr %a\n ret i64 %n', '', '', None, '', False),
        ('forward', '%x = call i64 @observer(ptr %a)\n ret i64 %x', 'declare i64 @observer(ptr)', '', None, '', False),
        ('pointer-test', '%x = ptrtoint ptr %a to i64\n %p = icmp eq ptr %a, null\n %r = select i1 %p, i64 0, i64 %x\n ret i64 %r', '', '', None, '', True),
        ('gep', '%p = getelementptr i8, ptr %a, i64 1\n %x = ptrtoint ptr %p to i64\n ret i64 %x', '', '', None, '', True),
        ('escaped', plain, '@held = global ptr @root', '', None, '', False),
        ('aliased', plain, '@held = alias i64 (ptr, ptr, ptr, ptr, ptr, i64), ptr @root', '', None, '', False),
        ('nonnull', plain, '', 'nonnull', None, '', True),
        ('byval', plain, '', 'byval(i64)', None, '', False),
        ('tagged', plain, '', '', None, ', annotations: !7', False),
        ('wrong-source', plain, '', '', '!2, !3, !3, !3, !3, !2', '', False),
    ]
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-scalar-arg-packets,verify']
    for name, body, extra, attributes, signature, tag, expected in cases:
        if name.startswith('stored-'):
            body = 'call void @llvm.dbg.value(metadata ptr %b, metadata !16, metadata !DIExpression())\n' + body
            extra += '''
declare void @llvm.dbg.value(metadata, metadata, metadata)
!16 = !DILocalVariable(name: "output", arg: 2, scope: !4, file: !1, line: 1, type: !15)
'''
        if name in ('stored-incoming-nonnull-output', 'stored-incoming-nonnull-owned'):
            extra = extra.replace('type: !15)', 'type: !15, annotations: !17)')
        p = source(name, body, extra, attributes, signature, tag)
        output = a.out / (name + '.bc')
        run(name, [*opt, p, '-o', output])
        text = run(name + '-ir', ['llvm-dis-18', output, '-o', '-'])
        assert ('__ebpfos_address_bits' in text or '__ebpfos_unused_argument' in text) == expected, name
        if name in ('copy-dynamic', 'copy-fixed'):
            assert '__ebpfos_read_8_a1' in text
            assert 'call void @llvm.memcpy' not in text
            assert 'store i8' in text
        if expected:
            assert 'ebpfos.source.value-abi' in text
            run(name + '-repeat', [*opt, output, '-o', a.out / (name + '-twice.bc')])
            twice = run(name + '-twice-ir', ['llvm-dis-18', a.out / (name + '-twice.bc'), '-o', '-'])
            assert text.splitlines()[1:] == twice.splitlines()[1:]
            if name in ('load', 'volatile-read', 'nonnull-read', 'pointer-read', 'pointer-chain', 'stored-incoming-dereference'):
                assert '__ebpfos_read_' in text and 'arg:untrusted' in text
                assert 'read.address' in text and 'inttoptr' in text
            if name.startswith('unused'):
                assert '__ebpfos_unused_argument' in text and 'ptrtoint' not in text
            if name == 'unused-call':
                assert 'call ptr @effect()' in text and 'store i64 0,' in text
        else:
            run(name + '-before', ['opt-18', '-passes=verify', p, '-o', a.out / (name + '-before.bc')])
            # LLVM can reserialize an unchanged module differently. Compare
            # its complete canonical IR, as for the idempotence check above.
            before = run(name + '-before-ir', ['llvm-dis-18', a.out / (name + '-before.bc'), '-o', '-'])
            assert text.splitlines()[1:] == before.splitlines()[1:], name
    # Retain the non-first read formal through extraction. Changed definitions
    # must override their earlier read contract rather than trusting the tag.
    forwarded = source('forward-contract', '%r = call i64 @forward(ptr %b, ptr %a)\n ret i64 %r',
                       forwarding, signature=slot_signature)
    prepared = a.out / 'forward-prepared'
    run('forward-prepare', [a.units.resolve(), '--prepare', '--input', forwarded, '--out', prepared])
    described = run('forward-described', ['llvm-dis-18', prepared / 'linked.bc', '-o', '-'])
    assert '"ebpfos.read.graph"="read"' in described
    units = a.out / 'forward-units'
    run('forward-extract', [a.units.resolve(), '--input', prepared / 'linked.bc', '--out', units])
    rows = list(csv.DictReader((units / 'functions-0.tsv').open(), delimiter='\t'))
    index = next(row['id'] for row in rows if row['function'] == 'root')
    run('forward-declaration', [*opt, units / (index + '.bc'), '-o', a.out / 'forward-caller.bc'])
    assert 'ADDRESS_VALUE_ARGUMENTS root arguments=1' in (a.out / 'forward-declaration.log').read_text()
    changed = a.out / 'forward-changed.ll'
    changed.write_text(described.replace('%value = load volatile ptr, ptr %input',
                       'store ptr null, ptr %input, align 8\n  %value = load volatile ptr, ptr %input'))
    run('forward-recheck', [*opt, changed, '-o', a.out / 'forward-rechecked.bc'])
    assert 'ADDRESS_VALUE_ARGUMENTS root' not in (a.out / 'forward-recheck.log').read_text()

    copied = source('copy-contract', '%r = call i64 @forward(ptr %b, ptr %a)\n ret i64 %r',
                    copy_forwarding, signature=slot_signature)
    prepared = a.out / 'copy-prepared'
    run('copy-prepare', [a.units.resolve(), '--prepare', '--input', copied, '--out', prepared])
    described = run('copy-described', ['llvm-dis-18', prepared / 'linked.bc', '-o', '-'])
    assert 'call void @llvm.memcpy' not in described and 'load i8' in described
    assert '"ebpfos.read.graph"="read"' in described
    units = a.out / 'copy-units'
    run('copy-extract', [a.units.resolve(), '--input', prepared / 'linked.bc', '--out', units])
    rows = list(csv.DictReader((units / 'functions-0.tsv').open(), delimiter='\t'))
    index = next(row['id'] for row in rows if row['function'] == 'root')
    run('copy-declaration', [*opt, units / (index + '.bc'), '-o', a.out / 'copy-caller.bc'])
    assert 'ADDRESS_VALUE_ARGUMENTS root arguments=1' in (a.out / 'copy-declaration.log').read_text()

    # Later optimization must retain the prepared slot choice, even when a
    # different reader becomes eligible or the chosen load disappears. A
    # marker never authorizes a changed body that now writes through the slot.
    choice = source('read-choice', '%x = load i64, ptr %a\n %y = load i64, ptr %b\n %z = add i64 %x, %y\n ret i64 %z')
    choice_text = choice.read_text().replace('ptr %b,', 'ptr "ebpfos.address.value"="read" %b,', 1)
    choice_text = choice_text.replace('store volatile i64 %n, ptr %b, !dbg !14', '')
    for name, text, expected in [
        ('read-choice', choice_text, True),
        ('read-choice-dead', choice_text.replace('%y = load i64, ptr %b', '%y = add i64 %n, 0'), True),
        ('read-choice-write', choice_text.replace('%y = load i64, ptr %b',
            'store volatile i64 %n, ptr %b, !dbg !14\n %y = load i64, ptr %b'), False),
    ]:
        p = a.out / (name + '.ll'); p.write_text(text)
        output = a.out / (name + '.bc'); run(name, [*opt, p, '-o', output])
        if expected:
            lowered = run(name + '-ir', ['llvm-dis-18', output, '-o', '-'])
            assert 'r0,2,3,4,;' in lowered and '__ebpfos_address_bits' in lowered
        else:
            baseline = a.out / (name + '-before.bc')
            run(name + '-before', ['opt-18', '-passes=verify', p, '-o', baseline])
            assert same_ir(output, baseline)
    # Input packing retains the LLVM pointer result and source prototype.
    pointer_result = source('pointer-result', 'ret ptr null')
    pointer_result.write_text(pointer_result.read_text().replace('define i64 @root', 'define ptr @root', 1)
                              .replace('!6 = !{!2,', '!6 = !{!3,', 1))
    output = a.out / 'pointer-result.bc'
    run('pointer-result-lower', [*opt, pointer_result, '-o', output])
    revised = run('pointer-result-ir', ['llvm-dis-18', output, '-o', '-'])
    assert 'define ptr @root(ptr %b, ptr %c, ptr %d, ptr %e,' in revised
    assert 'ebpfos.source.value-abi' in revised and '__ebpfos_unused_argument' in revised
    assert 'ret ptr null' in revised and 'scalar.args.missing' in revised
    run('pointer-result-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                                  output, '-o', a.out / 'pointer-result.o'])
    # The forwarding definition precedes its callee. Preparation must carry
    # ignored slots through extraction, regardless of module order. A retained
    # descriptor never licenses forwarding to a body that now observes it.
    forwarding = source('forwarding', 'ret i64 %n')
    text = forwarding.read_text()
    forward = '''define i64 @forward(ptr %a, ptr %b, ptr %c, ptr %d, ptr %e, i64 %n) !dbg !15 {
 %r = call i64 @root(ptr %a, ptr %b, ptr %c, ptr %d, ptr %e, i64 %n), !dbg !16
 ret i64 %r, !dbg !16
}
'''
    debug = '''
!15 = distinct !DISubprogram(name: "forward", scope: !1, file: !1, line: 1, type: !5, spFlags: DISPFlagDefinition, unit: !0)
!16 = !DILocation(line: 1, column: 1, scope: !15)
'''
    for order in ('caller-first', 'callee-first'):
        p = a.out / (order + '.ll')
        p.write_text((text.replace('define i64 @root', forward + 'define i64 @root', 1)
                      if order == 'caller-first' else text + forward) + debug)
        prepared = a.out / (order + '-prepared')
        run(order + '-prepare', [a.units.resolve(), '--input', p, '--out', prepared, '--prepare'])
        described = run(order + '-described', ['llvm-dis-18', prepared / 'linked.bc', '-o', '-'])
        for name in ('root', 'forward'):
            prototype = next(line for line in described.splitlines()
                             if line.startswith('define') and '@' + name + '(' in line)
            assert '"ebpfos.address.value"="unused" %a' in prototype
        lowered = a.out / (order + '-lowered.bc')
        run(order + '-lower', [*opt, prepared / 'linked.bc', '-o', lowered])
        run(order + '-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                                lowered, '-o', a.out / (order + '.o')])
        revised = run(order + '-revised', ['llvm-dis-18', lowered, '-o', '-'])
        assert 'call i64 @root' in revised and revised.count('store volatile i64 ') == 4
    changed = a.out / 'forwarding-changed-body.ll'
    changed.write_text(text.replace('ptr  %a', 'ptr "ebpfos.address.value"="unused" %a', 1)
                      .replace('ret i64 %n', 'store i64 %n, ptr %a, !dbg !14\n ret i64 %n', 1)
                      .replace('define i64 @root', forward + 'define i64 @root', 1) + debug)
    unchanged = a.out / 'forwarding-changed-before.bc'
    output = a.out / 'forwarding-changed-after.bc'
    run('forwarding-changed-before', ['opt-18', '-passes=verify', changed, '-o', unchanged])
    run('forwarding-changed-after', [*opt, changed, '-o', output])
    assert same_ir(output, unchanged)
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
                               ('unused-bad', 'record_b', 'ret i64 %n'),
                               ('read-good', 'record_a', '%x = load i64, ptr %a\n ret i64 %x'),
                               ('read-bad', 'record_b', '%x = load i64, ptr %a\n ret i64 %x')]:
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
    for name in ('good', 'bad', 'unused-good', 'unused-bad', 'read-good', 'read-bad'):
        caller = name.rsplit('-', 1)[0] + '-good' if '-' in name else 'good'
        table = a.out / (name + '-table.tsv')
        table.write_text('function\tunit\ncaller\t' + str(tables[caller]['caller']) +
                         '\nroot\t' + str(tables[name]['root']) + '\n')
        run(name + '-link', [a.linker.resolve(), '--units', table.resolve(),
            '--members', (a.out / 'members').resolve(), '--out', (a.out / (name + '-linked.bc')).resolve(),
            '--graph', (a.out / (name + '-graph.tsv')).resolve()], fail=name.endswith('bad'))
    # Returned incoming views require address words even for a small register
    # signature. The original source prototype survives; loads remain checked
    # and a call returning a view must not conceal a subsequent write.
    returned_source=a.out/'returned-source.c'
    returned_source.write_text(r'''
typedef unsigned long word;
struct node { struct node *volatile next; word value; };
extern const struct node *unknown_result(const struct node *);
const struct node *saved_result;
const struct node *identity_only(const struct node *p) { return p; }
__attribute__((noinline)) const struct node *identity(const struct node *p) {
    return p && *(const volatile word *)&p->value == ~(word)0 ? 0 : p;
}
const struct node *incoming(const struct node *p,word n) { return p && (p->value & n) ? p : 0; }
__attribute__((noinline)) const unsigned char *member(const struct node *p,word n) {
    return p && p->value != ~n ? (const unsigned char *)&p->value+(n&7) : 0;
}
const struct node *mixed(const struct node *p,word n) { return !p || (p->value & n) ? p : p->next; }
const struct node *forwarded(const struct node *p,word n) {
    const struct node *q=identity(p);return q && (q->value & n) ? q : 0;
}
__attribute__((noinline)) word view_consumer(const struct node *p,word n) {
    const struct node *q=identity(p);return q ? q->value ^ n : n;
}
word view_scalar_forward(const struct node *p,word n) { return view_consumer(p,n) + n; }
__attribute__((noinline)) word view_scalar_bits(const struct node *p) { return (word)identity(p); }
word view_scalar_decode(const struct node *p) {
    const struct node *q=(const struct node *)view_scalar_bits(p);return q ? q->value : 0;
}
word view_scalar_decode_write(const struct node *p,word n) {
    struct node *q=(struct node *)view_scalar_bits(p);q->value=n;return n;
}
word view_scalar_member(const struct node *p,word n) {
    const unsigned char *q=member(p,n);return q ? *q : n;
}
word view_scalar_write(const struct node *p,word n) {
    struct node *q=(struct node *)identity(p);q->value=n;return n;
}
word view_scalar_escape(const struct node *p,word n) {
    saved_result=identity(p);return n;
}
word view_scalar_unknown(const struct node *p,word n) {
    const struct node *q=unknown_result(p);return q ? q->value : n;
}
word view_scalar_atomic(const struct node *p,word n) {
    const struct node *q=identity(p);return __atomic_load_n(&q->value,__ATOMIC_RELAXED) ^ n;
}
// Alignment bits remain scalar after narrowing; the source base supplies
// the pointer independently. Exercise the returned view and its caller.
__attribute__((noinline)) const unsigned char *aligned_view(const void *p,word n) {
    unsigned offset=8-((unsigned)(word)p&7);
    const unsigned char *q=(const unsigned char *)p+offset+(n&7);
    return *q?q:0;
}
word aligned_forward(const void *p,word n) { return aligned_view(p,n)!=0; }
const unsigned char *null_index(const void *p) {
    const unsigned char *q=(const unsigned char *)0+(unsigned)(word)p;
    return *q?q:0;
}
const unsigned char *rebuilt_index(const void *p,word base) {
    const unsigned char *q=(const unsigned char *)base+(unsigned)(word)p;
    return *q?q:0;
}
const unsigned char *alignment_write(const void *p) {
    unsigned char *q=(unsigned char *)p+(8-((unsigned)(word)p&7));
    *q=7;return q;
}
const struct node *loaded(const struct node *p) { return p->next; }
const struct node *hidden_write(const struct node *p,word n) {
    struct node *q=(struct node *)identity(p);q->value=n;return q;
}
const struct node *writer(const struct node *p,word n) { ((struct node *)p)->value=n;return p; }
const struct node *atomic_reader(const struct node *p) {
    return __atomic_load_n(&p->value,__ATOMIC_RELAXED) ? p : 0;
}
const struct node *escaped(const struct node *p) { saved_result=p;return p; }
const struct node *unknown_reader(const struct node *p) { return unknown_result(p); }
const struct node __attribute__((btf_type_tag("owner"))) *tagged_result(const struct node *p) { return p; }
const struct node *tagged_input(const struct node __attribute__((btf_type_tag("owner"))) *p) { return p; }
const struct node *short_roundtrip(const struct node *p) { return (const struct node *)(word)(unsigned)(word)p; }
__attribute__((noinline)) word indexed_read(const struct node *p,word n) {
    return p[(((word)p>>4)^n)&3].value;
}
word indexed_forward(const struct node *p,word n) { return indexed_read(p,n)^p->value; }
word indexed_loaded(const struct node *p,word n) {
    const struct node *q=p->next;return q[(((word)q>>4)^n)&3].value;
}
''')
    returned_bc=a.out/'returned-source.bc'
    run('returned-source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks',
                           '-emit-llvm','-c',returned_source,'-o',returned_bc])
    # Clang folds a null-based C GEP into a full-width mask/inttoptr,
    # already handled by the representation ABI. Retain a real narrowed GEP
    # here to test the new index terminal without that frontend rewrite.
    original_returned=run('returned-source-ir',['llvm-dis-18',returned_bc,'-o','-'])
    null_body=re.search(r'^define[^\n]+@null_index\(.*?^}',original_returned,re.M|re.S).group()
    null_gep=null_body.splitlines()[0]+"""
  %bits = ptrtoint ptr %0 to i64
  %narrow = trunc i64 %bits to i32
  %index = getelementptr i8, ptr null, i32 %narrow
  %byte = load i8, ptr %index
  %zero = icmp eq i8 %byte, 0
  %result = select i1 %zero, ptr null, ptr %index
  ret ptr %result
}"""
    location=re.search(r'!dbg (![0-9]+)',null_body.split('\n',1)[1]).group(1)
    null_gep='\n'.join(line+', !dbg '+location if line.startswith('  %') or line.startswith('  ret ') else line
                       for line in null_gep.splitlines())
    (a.out/'returned-null-index.ll').write_text(original_returned.replace(null_body,null_gep))
    run('returned-null-index',['llvm-as-18',a.out/'returned-null-index.ll','-o',returned_bc])
    returned_prepared=a.out/'returned-prepared'
    run('returned-prepare',[a.units.resolve(),'--prepare','--input',returned_bc,'--out',returned_prepared])
    returned_text=run('returned-described',['llvm-dis-18',returned_prepared/'linked.bc','-o','-'])
    returning=('identity_only','identity','incoming','member','mixed','forwarded','short_roundtrip',
               'view_consumer','view_scalar_forward','view_scalar_member','view_scalar_bits','view_scalar_decode',
               'aligned_view','aligned_forward')
    excluded=('loaded','hidden_write','writer','atomic_reader','escaped','unknown_reader',
              'tagged_result','tagged_input','view_scalar_write','view_scalar_escape',
              'view_scalar_unknown','view_scalar_atomic','view_scalar_decode_write',
              'null_index','rebuilt_index','alignment_write')
    for name in (*returning,*excluded):
        prototype=next(l for l in returned_text.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
        assert ('"ebpfos.address.value"="read-result"' in prototype)==(name in returning),name
        if name in returning:assert '"ebpfos.read.graph"="read"' not in prototype,name
    lowered=a.out/'returned-lowered.bc'
    run('returned-lower',[*opt,returned_prepared/'linked.bc','-o',lowered])
    lowered_text=run('returned-revised',['llvm-dis-18',lowered,'-o','-'])
    for name in returning:
        prototype=next(l for l in lowered_text.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
        assert 'ebpfos.source.value-abi' in prototype and '%scalar_tail' in prototype,prototype
    for name in ('indexed_read','indexed_forward'):
        prototype=next(l for l in returned_text.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
        assert '"ebpfos.address.value"="read"' in prototype and '"ebpfos.read.graph"="read"' in prototype,prototype
        prototype=next(l for l in lowered_text.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
        assert 'ebpfos.source.value-abi' in prototype,prototype
        # The closed input uses checked readers; a retained extent for its
        # former memory parameter cannot pin the address-word interface.
        assert '%scalar_tail' in prototype,prototype
    loaded_header=next(l for l in returned_text.splitlines() if l.startswith('define ') and '@indexed_loaded(' in l)
    assert '"ebpfos.address.value"="read"' not in loaded_header,loaded_header
    run('returned-index-repeat',[*opt,lowered,'-o',a.out/'returned-index-repeat.bc'])
    assert same_ir(lowered,a.out/'returned-index-repeat.bc')
    identity_body=re.search(r'^define[^\n]+@identity\(.*?^}',returned_text,re.M|re.S).group()
    (a.out/'returned-caller-first.ll').write_text(returned_text.replace(identity_body,'')+'\n'+identity_body+'\n')
    run('returned-caller-first-lower',[*opt,a.out/'returned-caller-first.ll','-o',a.out/'returned-caller-first.bc'])
    caller_first=run('returned-caller-first-ir',['llvm-dis-18',a.out/'returned-caller-first.bc','-o','-'])
    forwarded_line=next(l for l in caller_first.splitlines() if l.startswith('define ') and '@forwarded(' in l)
    assert '%scalar_tail' in forwarded_line,forwarded_line
    # A stale descriptor cannot scalarize an available body that now writes.
    changed=returned_text
    writer_line=next(l for l in changed.splitlines() if l.startswith('define ') and '@writer(' in l)
    changed=changed.replace(writer_line,writer_line.replace('@writer(ptr ', '@writer(ptr "ebpfos.address.value"="read-result" ',1))
    (a.out/'returned-changed.ll').write_text(changed)
    run('returned-changed',[*opt,a.out/'returned-changed.ll','-o',a.out/'returned-changed.bc'])
    changed_text=run('returned-changed-ir',['llvm-dis-18',a.out/'returned-changed.bc','-o','-'])
    writer_line=next(l for l in changed_text.splitlines() if l.startswith('define ') and '@writer(' in l)
    assert '%scalar_tail' not in writer_line,writer_line
    # LLVM's optimized C truncation is an exact full-width mask, which is a
    # supported address representation. Keep explicit narrow SSA steps outside
    # the graph instead of pretending that the optimized C still contains them.
    narrow=returned_text.replace(' "ebpfos.address.value"="read-result"','')
    narrow=narrow.replace('%3 = and i64 %2, 4294967295,',
                          '%narrow = trunc i64 %2 to i32\n  %3 = zext i32 %narrow to i64,')
    assert '%narrow = trunc i64 %2 to i32' in narrow
    (a.out/'returned-narrow.ll').write_text(narrow)
    run('returned-narrow-prepare',[a.units.resolve(),'--prepare','--input',a.out/'returned-narrow.ll',
                                    '--out',a.out/'returned-narrow-prepared'])
    narrow_text=run('returned-narrow-described',['llvm-dis-18',a.out/'returned-narrow-prepared/linked.bc','-o','-'])
    narrow_line=next(l for l in narrow_text.splitlines() if l.startswith('define ') and '@short_roundtrip(' in l)
    assert '"ebpfos.address.value"="read-result"' not in narrow_line,narrow_line
    # Real strchr callers carry dereferenceable facts for literal strings.
    # Such facts must not make preparation and the extracted root choose
    # different physical interfaces; special calling conventions still fail.
    promised=returned_text.replace(' "ebpfos.address.value"="read-result"','')
    promised=promised.replace('call ptr @identity(ptr noundef %0)',
                              'call ptr @identity(ptr noundef nonnull noalias align 8 dereferenceable(16) %0)')
    assert 'nonnull noalias align 8 dereferenceable(16)' in promised
    (a.out/'returned-promised.ll').write_text(promised)
    run('returned-promised-prepare',[a.units.resolve(),'--prepare','--input',a.out/'returned-promised.ll',
                                     '--out',a.out/'returned-promised-prepared'])
    promised_text=run('returned-promised-described',['llvm-dis-18',a.out/'returned-promised-prepared/linked.bc','-o','-'])
    identity_line=next(l for l in promised_text.splitlines() if l.startswith('define ') and '@identity(' in l)
    assert '"ebpfos.address.value"="read-result"' in identity_line,identity_line
    run('returned-promised-lower',[*opt,a.out/'returned-promised-prepared/linked.bc','-o',a.out/'returned-promised.bc'])
    promised_lowered=run('returned-promised-ir',['llvm-dis-18',a.out/'returned-promised.bc','-o','-'])
    identity_line=next(l for l in promised_lowered.splitlines() if l.startswith('define ') and '@identity(' in l)
    assert '%scalar_tail' in identity_line,identity_line
    # Production extraction must preserve the same interface when the caller
    # sees only the prepared read-result declaration.
    extracted=a.out/'returned-extracted'
    run('returned-extract',[a.units.resolve(),'--input',a.out/'returned-promised-prepared/linked.bc','--out',extracted])
    rows=list(csv.DictReader((extracted/'functions-0.tsv').open(),delimiter='\t'))
    for name in ('identity','forwarded','indexed_read','indexed_forward',
                 'view_consumer','view_scalar_forward','view_scalar_member','aligned_view','aligned_forward'):
        row=next(row for row in rows if row['function']==name)
        lowered=a.out/('returned-extracted-'+name+'.bc')
        run('returned-extracted-'+name+'-lower',[*opt,extracted/(row['id']+'.bc'),'-o',lowered])
        text=run('returned-extracted-'+name+'-ir',['llvm-dis-18',lowered,'-o','-'])
        header=next(l for l in text.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
        assert '%scalar_tail' in header,header
        if name=='forwarded':
            declaration=next(l for l in text.splitlines() if l.startswith('declare ') and '@identity(' in l)
            assert 'ptr nocapture readonly' in declaration and 'ebpfos.source.value-abi' in declaration,declaration
        if name=='indexed_forward':
            declaration=next(l for l in text.splitlines() if l.startswith('declare ') and '@indexed_read(' in l)
            assert 'ptr nocapture readonly' in declaration and 'ebpfos.source.value-abi' in declaration,declaration
    summary = {'positive_cases': sum(case[-1] for case in cases), 'excluded_cases': sum(not case[-1] for case in cases),
               'read_address_argument_type_checks': True, 'idempotent': True,
               'pointer_result_and_source_prototype_retained': True,
               'prepared_reader_slot_retained_and_body_rechecked': True,
               'ignored_forwarding_propagates_in_either_module_order_and_rechecks_bodies': True,
               'read_forwarding_declarations_retained_and_changed_bodies_rechecked': True,
               'extracted_logical_abi_preserved': True, 'linker_refuses_pointer_record_mismatch': True,
               'callback_table_source_prototype_preserved': True,
               'unused_argument_linker_refuses_pointer_record_mismatch': True,
               'unused_call_preserves_operand_effects': True,
               'returned_view_profiles':len(returning),'excluded_returned_view_profiles':len(excluded),
               'returned_call_results_checked_for_writes':True,
               'scalar_return_callers_close_returned_view_uses':True,
               'explicit_narrow_address_roundtrip_excluded':True,
               'pointer_promises_do_not_change_prepared_result_interface':True,
               'returned_views_lower_in_either_module_order_and_after_extraction':True,
               'pointer_derived_indices_use_prepared_address_words_after_extraction':True,
               'narrowed_alignment_indices_and_forwarded_views_retained':True,
               'null_and_reconstructed_index_bases_excluded':True,
               'loaded_indices_keep_input_interface_and_packed_records_are_not_repacked':True,
               'stock_admission_claim': False}
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
