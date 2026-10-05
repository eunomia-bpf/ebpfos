#!/usr/bin/env python3
"""Regression for retained locals copied by CloneFunctionInto's ABI cloning."""
from pathlib import Path
import re
import subprocess
import tempfile

SOURCE = Path(__file__).with_name('pass.cpp')
IR = '''source_filename = "scope.c"
target triple = "bpf"
define i64 @packed(i64 %value) !dbg !4 {
  ret i64 %value, !dbg !10
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!11, !12}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "scope-test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "scope.c", directory: "/")
!2 = !DISubroutineType(types: !3)
!3 = !{!13, !13}
!4 = distinct !DISubprogram(name: "packed", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !0, retainedNodes: !6)
!5 = distinct !DISubprogram(name: "packed", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !0, retainedNodes: !6)
!6 = !{!7, !9}
!7 = !DILocalVariable(name: "value", arg: 1, scope: !5, file: !1, line: 1, type: !13)
!8 = distinct !DILexicalBlock(scope: !5, file: !1, line: 2, column: 1)
!9 = !DILabel(scope: !8, name: "done", file: !1, line: 2)
!10 = !DILocation(line: 1, column: 1, scope: !4)
!11 = !{i32 2, !"Debug Info Version", i32 3}
!12 = !{i32 2, !"Dwarf Version", i32 4}
!13 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
'''


def main():
    with tempfile.TemporaryDirectory(prefix='retained-scopes-') as temporary:
        work = Path(temporary)
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags', '--libs',
             'core', 'passes', 'transformutils'], text=True).split()
        plugin = work / 'inline.so'
        subprocess.run(['clang++', '-fPIC', '-shared', str(SOURCE), '-o',
                        str(plugin), *flags, '-Wl,-z,defs'], check=True)
        source = work / 'scope.ll'
        source.write_text(IR)
        normalized = work / 'normalized.ll'
        subprocess.run(['opt', '-load-pass-plugin=' + str(plugin),
                        '-passes=p-entry-inline,p-retained-debug-scopes,verify',
                        '-S', str(source), '-o', str(normalized)], check=True)
        text = normalized.read_text()
        nodes = dict(re.findall(r'^!(\d+) = (.*)$', text, re.MULTILINE))
        owner = re.search(r'define .*@packed.*!dbg !(\d+)', text)[1]
        retained = re.search(r'retainedNodes: !(\d+)', nodes[owner])[1]
        local, label = re.findall(r'!(\d+)', nodes[retained])
        assert f'scope: !{owner},' in nodes[local], nodes[local]
        block = re.search(r'scope: !(\d+)', nodes[label])[1]
        assert f'scope: !{owner},' in nodes[block], nodes[block]
        assert 'arg: 1' in nodes[local] and 'name: "value"' in nodes[local]
        assert 'name: "done"' in nodes[label]
        assert 'name: "long", size: 64' in text
        subprocess.run(['llc', '-mtriple=bpf', '-filetype=obj', str(normalized),
                        '-o', str(work / 'scope.o')], check=True)
        sections = subprocess.check_output(
            ['llvm-readelf', '-S', str(work / 'scope.o')], text=True)
        assert '.BTF ' in sections and '.BTF.ext ' in sections
    print('PASS: cloned retained locals and labels keep their owner and BTF types')


if __name__ == '__main__':
    main()
