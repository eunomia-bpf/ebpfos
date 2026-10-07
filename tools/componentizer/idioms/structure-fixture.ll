target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
%struct.folded = type { ptr, ptr }
%struct.state = type { i32, i32 }
@ops = constant %struct.folded {ptr @leaf_alias, ptr @writer}, !dbg !4
@counter = global i32 0
@leaf_alias = alias void (), ptr @leaf

define void @leaf() { ret void }
define void @writer(ptr %object) !dbg !13 {
  %field = getelementptr %struct.state, ptr %object, i64 0, i32 1
  store i32 7, ptr %field, !dbg !14
  %old = atomicrmw add ptr @counter, i32 1 monotonic
  ret void
}
define void @caller(ptr %target) {
  call void @leaf_alias()
  %entry = getelementptr %struct.folded, ptr @ops, i64 0, i32 0
  %fn = load ptr, ptr %entry
  call void %fn()
  store i32 4, ptr %target
  ret void
}
define void @stack_only() {
  %state = alloca %struct.state
  %field = getelementptr %struct.state, ptr %state, i64 0, i32 1
  store i32 9, ptr %field
  ret void
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!3}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "structure fixture", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "kernel-src/fs/fixture.c", directory: "/census")
!3 = !{i32 2, !"Debug Info Version", i32 3}
!4 = !DIGlobalVariableExpression(var: !5, expr: !DIExpression())
!5 = distinct !DIGlobalVariable(name: "ops", scope: !0, file: !1, line: 1, type: !6, isLocal: false, isDefinition: true)
!6 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "real_operations", file: !1, line: 1, size: 128, elements: !7)
!7 = !{!8, !9}
!8 = !DIDerivedType(tag: DW_TAG_member, name: "read", scope: !6, file: !1, line: 1, baseType: !10, size: 64, offset: 0)
!9 = !DIDerivedType(tag: DW_TAG_member, name: "write", scope: !6, file: !1, line: 1, baseType: !10, size: 64, offset: 64)
!10 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !11, size: 64)
!11 = !DISubroutineType(types: !12)
!12 = !{null}

!13 = distinct !DISubprogram(name: "writer", scope: !1, file: !1, line: 3, type: !11, scopeLine: 3, spFlags: DISPFlagDefinition, unit: !0)
!14 = !DILocation(line: 4, column: 1, scope: !13)
