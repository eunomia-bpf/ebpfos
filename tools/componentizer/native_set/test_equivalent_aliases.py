#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generic identical-body alias controls, with no native entry execution."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    body = '  store i64 %n, ptr @state\n  %r = add i64 %n, 7\n  ret i64 %r\n'
    metadata = '''
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!10, !11}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "alias control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "helper.c", directory: ".", checksumkind: CSK_MD5, checksum: "0123456789abcdef0123456789abcdef")
!2 = !DISubroutineType(types: !3)
!3 = !{!4, !4}
!4 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!5 = distinct !DISubprogram(name: "helper", linkageName: "provider", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!6 = distinct !DISubprogram(name: "helper", linkageName: "renamed.7", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!10 = !{i32 2, !"Dwarf Version", i32 4}
!11 = !{i32 2, !"Debug Info Version", i32 3}
'''
    with tempfile.TemporaryDirectory() as directory:
        w = Path(directory)
        base = 'NATIVE_FUNCTION(provider, provider, KF_DESTRUCTIVE)\n'
        def check(label, changed=body, meta=metadata, extra='', attributes='', ambiguity=False, expected=False, reference=body):
            text = ('target triple = "x86_64-linux-gnu"\n'
                    '@state = internal global i64 0\n@other = internal global i64 0\n' + extra +
                    'define internal i64 @provider(i64 %n) !dbg !5 {\n' + reference + '}\n' +
                    'define internal i64 @renamed.7(i64 %n) ' + attributes + '!dbg !6 {\n' + changed + '}\n' +
                    'define i64 @caller(i64 %n) { %r = call i64 @renamed.7(i64 %n)\n ret i64 %r }\n')
            definition = base
            if ambiguity:
                text += 'define internal i64 @provider2(i64 %n) !dbg !13 {\n' + body + '}\n'
                meta += '\n!13 = distinct !DISubprogram(name: "helper", linkageName: "provider2", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)\n'
                definition += 'NATIVE_FUNCTION(provider2, provider2, KF_DESTRUCTIVE)\n'
            (w / 'source.ll').write_text(text + meta)
            subprocess.run(['opt-18', '-passes=verify', '-disable-output', w / 'source.ll'], check=True, capture_output=True)
            (w / 'base.def').write_text(definition)
            (w / 'requests').write_text('renamed.7\n')
            p = subprocess.run([args.tool.resolve(), w / 'source.ll', w / 'base.def', w / 'requests', w / 'out.def'],
                               check=True, capture_output=True, text=True)
            result = json.loads(p.stdout)
            assert result['selected'] == int(expected), (label, result)
            assert (w / 'out.def').read_text().startswith(definition)
            assert ('NATIVE_ALIAS("renamed.7", provider)' in (w / 'out.def').read_text()) == expected
        check('identical body', expected=True)
        check('different result', body.replace(', 7', ', 8'))
        check('different data object', body.replace('@state', '@other'))
        check('different store effects', body.replace('store i64', 'store volatile i64'))
        check('different callee identity', '  %r = call i64 @second(i64 %n)\n  ret i64 %r\n',
              reference='  %r = call i64 @first(i64 %n)\n  ret i64 %r\n',
              extra='declare i64 @first(i64)\ndeclare i64 @second(i64)\n')
        check('address exposure', extra='@address = internal global ptr @renamed.7\n')
        check('different attributes', attributes='nounwind ')
        check('different source', meta=metadata.replace('linkageName: "renamed.7", scope: !1, file: !1, line: 1',
                                                      'linkageName: "renamed.7", scope: !1, file: !1, line: 2'))
        check('multiple providers', ambiguity=True)
        check('metadata node identity', meta=metadata.replace('line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)\n!10',
                                                             'line: 1, type: !14, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)\n!14 = distinct !DISubroutineType(types: !3)\n!10'), expected=True)
        check('different logical argument type', meta=metadata.replace('line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)\n!10',
               'line: 1, type: !14, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)\n!14 = !DISubroutineType(types: !15)\n!15 = !{!4, !16}\n!16 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)\n!10'))
        print('11 generic controls PASS: body/global/callee/store/source/logical-type/attribute/address/provider differences refuse; metadata node identity does not substitute for the mandatory image ABI check')


if __name__ == '__main__':
    main()
