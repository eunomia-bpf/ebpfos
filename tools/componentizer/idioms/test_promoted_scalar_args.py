#!/usr/bin/env python3
"""Private IPA signatures and fixed stack storage; WK owns admission counts."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--units', type=Path,
                        help='whole-image preparer/extractor for private debug projection controls')
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append({'label': label, 'argv': argv, 'rc': result.returncode})
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        result.check_returncode()
        return result.stdout

    lower = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-scalar-arg-packets,verify']
    run('source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
        HERE / 'fixtures/promoted_scalar_args.c', '-o', a.out / 'source.bc'])
    run('ipa', ['opt-18', '-mtriple=x86_64-unknown-linux-gnu',
        '-passes=deadargelim,cgscc(argpromotion),verify', a.out / 'source.bc',
        '-o', a.out / 'ipa.bc'])
    before = run('ipa-ir', ['llvm-dis-18', a.out / 'ipa.bc', '-o', '-'])
    assert 'define internal fastcc i64 @promoted(i16 %.0.val' in before
    if a.units:
        # Extraction exports the root and clears its private debug flag. The
        # whole-image preparation must describe IPA's actual value arguments
        # before that information disappears; the public-source exclusions
        # below must still hold.
        prepared = a.out / 'prepared'
        run('prepare', [a.units.resolve(), '--input', a.out / 'ipa.bc',
                        '--out', prepared, '--prepare'])
        run('prepared-ir', ['llvm-dis-18', prepared / 'linked.bc', '-o', '-'])
        assert 'PRIVATE_PARAMETER_PROJECTIONS functions=2' in (a.out / 'prepare.log').read_text()
        for name, source in [('unprepared', a.out / 'ipa.bc'),
                             ('prepared', prepared / 'linked.bc')]:
            units = a.out / (name + '-units')
            run(name + '-extract', [a.units.resolve(), '--input', source, '--out', units])
            rows = list(csv.DictReader((units / 'functions-0.tsv').open(), delimiter='\t'))
            index = next(row['id'] for row in rows if row['function'] == 'promoted')
            fixed = a.out / (name + '-root.bc')
            run(name + '-root', [*lower, units / (index + '.bc'), '-o', fixed])
            text = run(name + '-root-ir', ['llvm-dis-18', fixed, '-o', '-'])
            assert 'DISPFlagLocalToUnit' not in text
            assert ('%scalar_tail' in text) == (name == 'prepared')
            if name == 'prepared':
                run(name + '-root-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3',
                    '-filetype=obj', fixed, '-o', a.out / (name + '-root.o')])
        # Preparation also retains its existing driver writer description.
        # Compare real native executable sections, rather than metadata bytes.
        for name, source in [('ipa', a.out / 'ipa.bc'), ('prepared', prepared / 'linked.bc')]:
            run(name + '-no-debug', ['opt-18', '-strip-debug', '-passes=verify', source,
                '-o', a.out / (name + '-no-debug.bc')])
            run(name + '-native-object', ['llc-18', '-mtriple=x86_64-unknown-linux-gnu',
                '-filetype=obj', a.out / (name + '-no-debug.bc'),
                '-o', a.out / (name + '-native.o')])
            run(name + '-native-code', ['llvm-objcopy-18', '--only-section=.text',
                '--only-section=syscall', '--output-target=binary',
                a.out / (name + '-native.o'), a.out / (name + '-native-code.bin')])
        assert (a.out / 'ipa-native-code.bin').read_bytes() == (a.out / 'prepared-native-code.bin').read_bytes()
    run('lower', [*lower, a.out / 'ipa.bc', '-o', a.out / 'fixed.bc'])
    after = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    assert '__ebpfos_bits16' in after
    assert 'functions=3 calls=3 parameter_projections=2' in (a.out / 'lower.log').read_text()
    assert 'arg:nonnull' not in after and 'arg:untrusted' not in after
    # The source record alloca must remain in the physical entry block.
    abi = after.split('define dso_local i64 @abi_control(', 1)[1].split('\n}', 1)[0]
    assert 'alloca %struct.record' in abi.split('scalar.args.missing:', 1)[0]
    run('repeat', [*lower, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])
    assert (a.out / 'fixed.bc').read_bytes() == (a.out / 'twice.bc').read_bytes()
    run('object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'fixed.bc', '-o', a.out / 'fixed.o'])

    # Exporting an original private clone is allowed. Public source prototypes,
    # unidentified pointers and conflicting identified scalar widths are not.
    for name, first, flags, observed, expected in [
        ('exported-private', 'i16', 'DISPFlagLocalToUnit | DISPFlagDefinition', False, True),
        ('public-source', 'i16', 'DISPFlagDefinition', False, False),
        ('missing-pointer', 'ptr', 'DISPFlagLocalToUnit | DISPFlagDefinition', False, False),
        ('identified-width', 'i16', 'DISPFlagLocalToUnit | DISPFlagDefinition', True, False),
        ('shared-source-signature', 'i16', 'DISPFlagLocalToUnit | DISPFlagDefinition', False, True),
    ]:
        source = a.out / (name + '.ll')
        arguments = ', '.join([first + ' %a'] + ['i64 %b' + str(i) for i in range(6)])
        # Stale source type: pointer for the promoted scalar; an extra scalar
        # makes the pointer case require a projection too.
        signature = '!{!2, !3, !2, !2, !2, !2, !2, !2' + (', !2' if first == 'ptr' else '') + '}'
        body = 'call void @llvm.dbg.value(metadata i16 %a, metadata !7, metadata !DIExpression()), !dbg !9\n' if observed else ''
        source.write_text('target triple = "bpf"\n' +
            'target datalayout = "e-p:64:64-i64:64-n32:64"\n' +
            'define i64 @root(' + arguments + ') !dbg !4 {\n' + body + 'ret i64 7\n}\n' +
            'declare void @llvm.dbg.value(metadata, metadata, metadata)\n' +
            '!llvm.dbg.cu = !{!0}\n!llvm.module.flags = !{!8}\n' +
            '!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, producer: "control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)\n' +
            '!1 = !DIFile(filename: "control", directory: ".")\n' +
            '!2 = !DIBasicType(name: "u64", size: 64, encoding: DW_ATE_unsigned)\n' +
            '!3 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !2, size: 64)\n' +
            '!4 = distinct !DISubprogram(name: "root", scope: !1, file: !1, line: 1, type: !5, spFlags: ' + flags + ', unit: !0)\n' +
            '!5 = !DISubroutineType(types: !6)\n!6 = ' + signature + '\n' +
            '!7 = !DILocalVariable(name: "a", arg: 1, scope: !4, file: !1, line: 1, type: !2)\n' +
            '!8 = !{i32 2, !"Debug Info Version", i32 3}\n' +
            '!9 = !DILocation(line: 1, column: 1, scope: !4)\n')
        if name == 'shared-source-signature':
            # A second clone still has the source pointer argument. Repairing
            # root must preserve its shared prototype and pointer description.
            source.write_text(source.read_text() +
                'define i64 @twin(ptr %p, i64 %b0, i64 %b1, i64 %b2, i64 %b3, i64 %b4, i64 %b5) !dbg !10 { ret i64 9 }\n' +
                '!10 = distinct !DISubprogram(name: "twin", scope: !1, file: !1, line: 1, type: !5, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition, unit: !0)\n')
        run(name, [*lower, source, '-o', a.out / (name + '.bc')])
        text = run(name + '-ir', ['llvm-dis-18', a.out / (name + '.bc'), '-o', '-'])
        assert ('%scalar_tail' in text) == expected
        if name == 'shared-source-signature':
            assert 'functions=2 calls=0 parameter_projections=1' in (a.out / (name + '.log')).read_text()
            assert 'define i64 @twin(ptr %p' in text
        if not expected:
            run(name + '-before', ['opt-18', '-passes=verify', source,
                '-o', a.out / (name + '-before.bc')])
            assert (a.out / (name + '.bc')).read_bytes() == (a.out / (name + '-before.bc')).read_bytes()
    # Two unrelated C contracts can have the same opaque LLVM signature. One
    # unrecoverable declaration must not disable a valid direct-only target;
    # escaped targets and indirect calls still require one consistent ABI.
    for escaped in (False, True):
        name = 'collision-escaped' if escaped else 'collision-direct'
        source = a.out / (name + '.ll')
        source.write_text('''target triple = "bpf"
target datalayout = "e-p:64:64-i64:64-n32:64"
declare !dbg !3 i64 @unrecoverable(i16, i64, i64, i64, i64, i64, i64)
define i64 @independent(i16 %a, i64 %b, i64 %c, i64 %d, i64 %e, i64 %f, i64 %g) !dbg !4 {
 %x = zext i16 %a to i64
 %n = add i64 %g, %x
 ret i64 %n
}
define i64 @caller(i64 %x) {
 %a = call i64 @independent(i16 7, i64 1, i64 2, i64 3, i64 4, i64 5, i64 %x)
 %b = call i64 @unrecoverable(i16 7, i64 1, i64 2, i64 3, i64 4, i64 5, i64 %a)
 ret i64 %b
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!8}
!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, producer: "control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "control", directory: ".")
!2 = !DIBasicType(name: "u64", size: 64, encoding: DW_ATE_unsigned)
!3 = !DISubprogram(name: "unrecoverable", scope: !1, file: !1, line: 1, type: !5, flags: DIFlagPrototyped, spFlags: 0)
!4 = distinct !DISubprogram(name: "independent", scope: !1, file: !1, line: 1, type: !6, spFlags: DISPFlagDefinition, unit: !0)
!5 = !DISubroutineType(types: !9)
!6 = !DISubroutineType(types: !10)
!7 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !2, size: 64)
!8 = !{i32 2, !"Debug Info Version", i32 3}
!9 = !{!2, !7, !2, !2, !2, !2, !2, !2}
!10 = !{!2, !11, !2, !2, !2, !2, !2, !2}
!11 = !DIBasicType(name: "u16", size: 16, encoding: DW_ATE_unsigned)
''')
        if escaped:
            source.write_text(source.read_text() + '''@held = global ptr @independent
define i64 @indirect(ptr %target, i64 %x) {
 %n = call i64 %target(i16 7, i64 1, i64 2, i64 3, i64 4, i64 5, i64 %x)
 ret i64 %n
}
''')
        run(name, [*lower, source, '-o', a.out / (name + '.bc')])
        text = run(name + '-ir', ['llvm-dis-18', a.out / (name + '.bc'), '-o', '-'])
        assert ('%scalar_tail' in text) != escaped
        assert 'declare !dbg' in text and '@unrecoverable(i16, i64, i64, i64, i64, i64, i64)' in text
        assert 'call i64 @unrecoverable(i16 7, i64 1, i64 2, i64 3, i64 4, i64 5, i64 %a)' in text
        if escaped:
            assert 'call i64 %target(i16 7, i64 1, i64 2, i64 3, i64 4, i64 5, i64 %x)' in text
        else:
            assert 'functions=1 calls=1 parameter_projections=0' in (a.out / (name + '.log')).read_text()
        run(name + '-repeat', [*lower, a.out / (name + '.bc'), '-o', a.out / (name + '-twice.bc')])
        repeated = run(name + '-repeat-ir', ['llvm-dis-18', a.out / (name + '-twice.bc'), '-o', '-'])
        assert text.splitlines()[1:] == repeated.splitlines()[1:]

    # Keep an unrelated declaration of the same physical shape beside the
    # existing C ABI control. This reproduces the whole-image collision without
    # changing any executed C body, and is also the differential-test input.
    run('collision-control-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c',
        HERE / 'fixtures/scalar_arg_packets.c', '-o', a.out / 'collision-control-source.bc'])
    run('collision-control-attributes', ['opt-18', '-passes=forceattrs,verify',
        *['-force-remove-attribute=' + function + ':' + attr
          for function in ('seven', 'seven_pointer_result', '__v_scalar_driver')
          for attr in ('target-cpu', 'target-features', 'tune-cpu')],
        a.out / 'collision-control-source.bc', '-o', a.out / 'collision-control-clean.bc'])
    control = run('collision-control-ir', ['llvm-dis-18', a.out / 'collision-control-clean.bc', '-o', '-'])
    nodes = dict(re.findall(r'^!(\d+) = (.*)$', control, re.MULTILINE))
    definition = next(line for line in control.splitlines() if line.startswith('define ') and '@seven(' in line)
    scope = nodes[re.search(r'!dbg !(\d+)', definition)[1]]
    file = re.search(r'file: !(\d+)', scope)[1]
    signature = nodes[re.search(r'type: !(\d+)', scope)[1]]
    types = re.findall(r'!(\d+)', nodes[re.search(r'types: !(\d+)', signature)[1]])
    first = max(map(int, nodes)) + 1
    types[1] = str(first)
    control += '''
@llvm.used = appending global [1 x ptr] [ptr @unused_contract], section ".llvm.metadata"
declare !dbg !SCOPE i64 @unused_contract(i64, i32, i64, i32, i8, i16, i64)
!POINTER = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !RESULT, size: 64)
!SCOPE = !DISubprogram(name: "unused_contract", scope: !FILE, file: !FILE, line: 1, type: !SIGNATURE, flags: DIFlagPrototyped, spFlags: 0)
!SIGNATURE = !DISubroutineType(types: !TYPES)
!TYPES = !{CONTENTS}
'''.replace('!POINTER', '!' + str(first)).replace('!SCOPE', '!' + str(first + 1)).replace(
        '!SIGNATURE', '!' + str(first + 2)).replace('!TYPES', '!' + str(first + 3)).replace(
        '!RESULT', '!' + types[0]).replace('!FILE', '!' + file).replace(
        'CONTENTS', ', '.join('!' + node for node in types))
    (a.out / 'collision-control.ll').write_text(control)
    run('collision-control-lower', [*lower, a.out / 'collision-control.ll', '-o', a.out / 'collision-control.bc'])
    # The shared control also exercises pointer returns. Both real targets
    # pack independently of the unrelated, incompatible declaration.
    assert 'functions=2 calls=2 parameter_projections=0' in (a.out / 'collision-control-lower.log').read_text()
    run('collision-control-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'collision-control.bc', '-o', a.out / 'collision-control.o'])

    summary = {'real_argument_promotion': True, 'dead_argument_projection': True,
        'fixed_entry_alloca_preserved': True, 'idempotent': True,
        'exported_private_clone': True, 'public_source_untouched': True,
        'unknown_pointer_untouched': True, 'identified_width_mismatch_untouched': True,
        'shared_source_signature_preserved': True,
        'unrelated_declaration_does_not_block_direct_target': True,
        'escaped_and_indirect_collision_group_unchanged': True,
        'whole_image_projection_before_root_export': bool(a.units),
        'stock_admission_claim': False}
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
