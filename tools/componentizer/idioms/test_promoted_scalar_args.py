#!/usr/bin/env python3
"""Private IPA signatures and fixed stack storage; WK owns admission counts."""
import argparse
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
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
    summary = {'real_argument_promotion': True, 'dead_argument_projection': True,
        'fixed_entry_alloca_preserved': True, 'idempotent': True,
        'exported_private_clone': True, 'public_source_untouched': True,
        'unknown_pointer_untouched': True, 'identified_width_mismatch_untouched': True,
        'shared_source_signature_preserved': True,
        'stock_admission_claim': False}
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
