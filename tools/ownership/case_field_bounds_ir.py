#!/usr/bin/env python3
"""A preceding debug member cannot own padding or an out-of-object offset."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(tool):
    plugin = Path(tool).resolve()
    ir = '''
    source_filename = "bounds.c"
    target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
    %struct.padded_state = type { [8 x i8], i64 }
    %struct.empty_state = type { i64, {} }
    %struct.flex_state = type { i64, [0 x i8] }
    define void @head(ptr %object) {
      %p = getelementptr %struct.padded_state, ptr %object, i64 0, i32 0, i64 0
      store i8 1, ptr %p, !tbaa !10
      ret void
    }
    define void @padding(ptr %object) {
      %p = getelementptr %struct.padded_state, ptr %object, i64 0, i32 0, i64 3
      store i8 1, ptr %p
      ret void
    }
    define void @tail(ptr %object) {
      %p = getelementptr %struct.padded_state, ptr %object, i64 0, i32 1
      store i64 1, ptr %p
      ret void
    }
    define void @one_past(ptr %object) {
      %p = getelementptr %struct.padded_state, ptr %object, i64 1
      store i8 1, ptr %p
      ret void
    }
    define void @empty_member(ptr %object) {
      %p = getelementptr %struct.empty_state, ptr %object, i64 1
      store i8 1, ptr %p
      ret void
    }
    define void @flex_base(ptr %object) {
      %p = getelementptr %struct.flex_state, ptr %object, i64 0, i32 1, i64 0
      store i8 1, ptr %p
      ret void
    }
    define void @flex_interior(ptr %object) {
      %p = getelementptr %struct.flex_state, ptr %object, i64 0, i32 1, i64 1
      store i8 1, ptr %p
      ret void
    }
    !llvm.dbg.cu = !{!0}
    !llvm.module.flags = !{!8}
    !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "bounds test", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2)
    !1 = !DIFile(filename: "bounds.c", directory: "/")
    !2 = !{!3, !15, !21}
    !3 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "padded_state", file: !1, size: 128, elements: !4)
    !4 = !{!5, !6}
    !5 = !DIDerivedType(tag: DW_TAG_member, name: "head", scope: !3, baseType: !7, size: 8)
    !6 = !DIDerivedType(tag: DW_TAG_member, name: "tail", scope: !3, baseType: !9, size: 64, offset: 64)
    !7 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)
    !8 = !{i32 2, !"Debug Info Version", i32 3}
    !9 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
    !10 = !{!11, !12, i64 0}
    !11 = !{!"struct.padded_state", !12, i64 0, !13, i64 8}
    !12 = !{!"omnipotent char", !14, i64 0}
    !13 = !{!"long", !12, i64 0}
    !14 = !{!"Simple C/C++ TBAA"}
    !15 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "empty_state", file: !1, size: 64, elements: !16)
    !16 = !{!17, !18}
    !17 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !15, baseType: !9, size: 64)
    !18 = !DIDerivedType(tag: DW_TAG_member, name: "empty", scope: !15, baseType: !19, size: 0, offset: 64)
    !19 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "empty", file: !1, size: 0, elements: !20)
    !20 = !{}
    !21 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "flex_state", file: !1, size: 64, elements: !22)
    !22 = !{!23, !24}
    !23 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !21, baseType: !9, size: 64)
    !24 = !DIDerivedType(tag: DW_TAG_member, name: "data", scope: !21, baseType: !25, offset: 64)
    !25 = !DICompositeType(tag: DW_TAG_array_type, baseType: !7, elements: !26)
    !26 = !{!27}
    !27 = !DISubrange(count: -1)
    '''
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / 'bounds.ll'
        source.write_text(ir)
        subprocess.run(['opt', f'-load-pass-plugin={plugin}', '-passes=default<O0>',
                        '-disable-output', str(source)], check=True,
                       env=dict(os.environ, E2_WHOLE_IR='1', E2_OWNERSHIP_DIR=directory))
        rows = [line.split('\t') for line in next(root.glob('*.tsv')).read_text().splitlines()
                if '\taccess\t' in line]
        exact = {row[3]: row[5] for row in rows if row[7] == 'exact'}
        assert exact == {'head': 'head', 'padding': '@bit24', 'tail': 'tail',
                         'one_past': '@bit128', 'empty_member': '@bit64',
                         'flex_base': 'data', 'flex_interior': '@bit72'}, exact
    print('Debug member bounds: padding/one-past/empty unnamed; flexible-array base retained without assumed capacity')
