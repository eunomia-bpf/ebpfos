#!/usr/bin/env python3
"""Source pointer debug types recover folded names; conflicts remain explicit."""
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile

plugin = Path(sys.argv[1]).resolve()
ir = '''
source_filename = "source_types.c"
target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
%struct.folded = type { i8, i8 }
declare void @llvm.dbg.value(metadata, metadata, metadata)
define void @recover(ptr %objects, i64 %index) !dbg !5 {
  call void @llvm.dbg.value(metadata ptr %objects, metadata !10, metadata !DIExpression()), !dbg !8
  %object = getelementptr %struct.folded, ptr %objects, i64 %index
  %field = getelementptr i8, ptr %object, i64 1
  store i8 1, ptr %field
  ret void
}
define void @conflict(ptr %objects) !dbg !5 {
  call void @llvm.dbg.value(metadata ptr %objects, metadata !10, metadata !DIExpression()), !dbg !8
  call void @llvm.dbg.value(metadata ptr %objects, metadata !11, metadata !DIExpression()), !dbg !8
  %field = getelementptr %struct.folded, ptr %objects, i64 0, i32 1
  store i8 1, ptr %field
  ret void
}
define void @incompatible(ptr %objects) !dbg !5 {
  call void @llvm.dbg.value(metadata ptr %objects, metadata !12, metadata !DIExpression()), !dbg !8
  %field = getelementptr %struct.folded, ptr %objects, i64 0, i32 1
  store i8 1, ptr %field
  ret void
}
define void @expression(ptr %objects) !dbg !5 {
  call void @llvm.dbg.value(metadata !{}, metadata !10, metadata !DIExpression()), !dbg !8
  call void @llvm.dbg.value(metadata ptr %objects, metadata !10, metadata !DIExpression(DW_OP_plus_uconst, 1)), !dbg !8
  %field = getelementptr %struct.folded, ptr %objects, i64 0, i32 1
  store i8 1, ptr %field
  ret void
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!2, !3}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "source_types.c", directory: "/")
!2 = !{i32 2, !"Dwarf Version", i32 4}
!3 = !{i32 2, !"Debug Info Version", i32 3}
!5 = distinct !DISubprogram(name: "test", scope: !1, file: !1, line: 1, type: !6, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!6 = !DISubroutineType(types: !7)
!7 = !{null}
!8 = !DILocation(line: 1, column: 1, scope: !5)
!10 = !DILocalVariable(name: "original", scope: !5, file: !1, line: 1, type: !20)
!11 = !DILocalVariable(name: "other", scope: !5, file: !1, line: 1, type: !21)
!12 = !DILocalVariable(name: "big", scope: !5, file: !1, line: 1, type: !22)
!20 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !23, size: 64)
!21 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !24, size: 64)
!22 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !25, size: 64)
!23 = !DIDerivedType(tag: DW_TAG_typedef, name: "original_state", baseType: !40)
!24 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "other_state", file: !1, size: 16, elements: !27)
!25 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "big_state", file: !1, size: 32, elements: !27)
!26 = distinct !DICompositeType(tag: DW_TAG_structure_type, file: !1, size: 16, elements: !27)
!27 = !{!28, !29}
!28 = !DIDerivedType(tag: DW_TAG_member, name: "first", scope: !26, baseType: !30, size: 8, offset: 0)
!29 = !DIDerivedType(tag: DW_TAG_member, name: "second", scope: !26, baseType: !30, size: 8, offset: 8)
!30 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_unsigned_char)
!40 = !DIDerivedType(tag: DW_TAG_typedef, name: "underlying_state", baseType: !26)
'''
# Each function needs its own subprogram and variable scopes, even when the
# synthetic source types are shared.
for i, name in enumerate(('recover', 'conflict', 'incompatible', 'expression')):
    base = 100 + i * 10
    body = re.search(rf'define void @{name}\(.*?\n}}', ir, re.S).group()
    updated = body.replace('!dbg !5', f'!dbg !{base}').replace('!dbg !8', f'!dbg !{base+1}')
    for j in range(3): updated = updated.replace(f'metadata !{10+j},', f'metadata !{base+2+j},')
    ir = ir.replace(body, updated)
    ir += f'\n!{base} = distinct !DISubprogram(name: "{name}", scope: !1, file: !1, line: 1, type: !6, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)\n'
    ir += f'!{base+1} = !DILocation(line: 1, column: 1, scope: !{base})\n'
    for j in range(3):
        ir += f'!{base+2+j} = !DILocalVariable(name: "view{j}", scope: !{base}, file: !1, line: 1, type: !{20+j})\n'
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    source = root / 'source.ll'
    source.write_text(ir)
    subprocess.run(['opt', f'-load-pass-plugin={plugin}', '-passes=default<O0>',
                    '-disable-output', str(source)], check=True,
                   env=dict(os.environ, E2_WHOLE_IR='1', E2_OWNERSHIP_DIR=directory))
    rows = [line.split('\t') for line in next(root.glob('*.tsv')).read_text().splitlines()]
    accesses = {(r[3], r[4], r[5]) for r in rows if r[1] == 'access'}
    assert ('recover', 'original_state', 'second') in accesses, accesses
    assert not any(r[0] == 'recover' and r[1] == 'folded' for r in accesses), accesses
    ambiguous = {r[3] for r in rows if r[1] == 'identity_ambiguous'}
    assert ambiguous == {'conflict', 'incompatible'}, ambiguous
    assert ('expression', 'folded', '@bit8') in accesses, accesses
print('Source types: typedef-backed folded names recovered; conflicting/layout-mismatched views explicit; expressions excluded')
