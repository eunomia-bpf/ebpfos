@leaf_alias = alias i32 (i32), ptr @leaf
declare i32 @native(i32)
declare void @llvm.dbg.value(metadata, metadata, metadata)

define i32 @leaf(i32 %value) { ret i32 %value }
define i32 @root(i32 %value) !dbg !5 {
  %answer = add i32 %value, 1, !dbg !10
  call void @llvm.dbg.value(metadata i32 %answer, metadata !13, metadata !DIExpression()), !dbg !12
  ret i32 %answer, !dbg !11
}
define i32 @caller(ptr %target) {
  %a = call i32 @leaf_alias(i32 0)
  %b = call i32 @native(i32 %a)
  %c = call i32 %target(i32 %b)
  call void asm sideeffect "", ""()
  ret i32 %c
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!3}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "body census fixture", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "fixture.c", directory: "/census")
!3 = !{i32 2, !"Debug Info Version", i32 3}
!4 = !DISubroutineType(types: !{})
!5 = distinct !DISubprogram(name: "root", scope: !1, file: !1, line: 1, type: !4, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!6 = distinct !DISubprogram(name: "leaf", linkageName: "leaf", scope: !1, file: !1, line: 2, type: !4, scopeLine: 2, spFlags: DISPFlagDefinition, unit: !0)
!7 = distinct !DISubprogram(name: "debug_only", scope: !1, file: !1, line: 3, type: !4, scopeLine: 3, spFlags: DISPFlagDefinition, unit: !0)
!10 = !DILocation(line: 2, column: 1, scope: !6, inlinedAt: !11)
!11 = !DILocation(line: 1, column: 1, scope: !5)
!12 = !DILocation(line: 3, column: 1, scope: !7, inlinedAt: !11)
!13 = !DILocalVariable(name: "value", scope: !7, file: !1, line: 3, type: !14)
!14 = !DIBasicType(name: "int", size: 32, encoding: DW_ATE_signed)
