source_filename = "inline-owners-fixture"
declare void @llvm.dbg.value(metadata, metadata, metadata)

define i32 @owner_a(i32 %x) !dbg !4 {
  %a = add i32 %x, 1, !dbg !20
  %b = add i32 %a, 2, !dbg !21
  %c = add i32 %b, 3, !dbg !22
  call void @llvm.dbg.value(metadata i32 %c, metadata !15, metadata !DIExpression()), !dbg !23
  ret i32 %c, !dbg !24
}
define i32 @owner_b(i32 %x) !dbg !8 {
  %a = add i32 %x, 4, !dbg !25
  ret i32 %a
}
define i32 @same(i32 %x) !dbg !5 {
  ret i32 %x, !dbg !26
}

!llvm.dbg.cu = !{!0, !1}
!llvm.module.flags = !{!30, !31}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2, producer: "fixture", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "fixture", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!2 = !DIFile(filename: "a.c", directory: "/kernel")
!3 = !DIFile(filename: "b.c", directory: "/kernel")
!4 = distinct !DISubprogram(name: "owner_a", scope: !2, file: !2, line: 1, type: !10, scopeLine: 1, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !0)
!5 = distinct !DISubprogram(name: "same", scope: !2, file: !2, line: 2, type: !10, scopeLine: 2, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !0)
!6 = distinct !DISubprogram(name: "same", scope: !3, file: !3, line: 2, type: !10, scopeLine: 2, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !1)
!7 = distinct !DISubprogram(name: "nested", scope: !2, file: !2, line: 3, type: !10, scopeLine: 3, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !0)
!8 = distinct !DISubprogram(name: "owner_b", scope: !3, file: !3, line: 1, type: !10, scopeLine: 1, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !1)
!9 = distinct !DISubprogram(name: "debug_only", scope: !2, file: !2, line: 4, type: !10, scopeLine: 4, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !0)
!10 = !DISubroutineType(types: !11)
!11 = !{!12, !12}
!12 = !DIBasicType(name: "int", size: 32, encoding: DW_ATE_signed)
!15 = !DILocalVariable(name: "unused", scope: !9, file: !2, line: 4, type: !12)
!16 = !DILocation(line: 1, column: 1, scope: !4)
!17 = !DILocation(line: 2, column: 1, scope: !5, inlinedAt: !16)
!18 = !DILocation(line: 1, column: 1, scope: !8)
!20 = !DILocation(line: 2, column: 2, scope: !5, inlinedAt: !16)
!21 = !DILocation(line: 3, column: 1, scope: !7, inlinedAt: !17)
!22 = !DILocation(line: 2, column: 3, scope: !5, inlinedAt: !17)
!23 = !DILocation(line: 4, column: 1, scope: !9, inlinedAt: !16)
!24 = !DILocation(line: 1, column: 2, scope: !4)
!25 = !DILocation(line: 2, column: 2, scope: !6, inlinedAt: !18)
!26 = !DILocation(line: 2, column: 1, scope: !5)
!30 = !{i32 2, !"Dwarf Version", i32 4}
!31 = !{i32 2, !"Debug Info Version", i32 3}
