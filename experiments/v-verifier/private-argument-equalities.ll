; Fixed compiler diagnostics, not rewritten kernel IR.
target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
define internal i64 @equal_reader(ptr %a, ptr %b) noinline {
  %x = ptrtoint ptr %a to i64
  %y = ptrtoint ptr %b to i64
  %d = sub i64 %y, %x
  ret i64 %d
}
define i64 @positive_equal(ptr %a) {
  %r = call i64 @equal_reader(ptr %a, ptr %a)
  ret i64 %r
}
define i64 @positive_other(ptr %a, ptr %b, i1 %choose) {
  %p = select i1 %choose, ptr %a, ptr %b
  %r = call i64 @equal_reader(ptr %p, ptr %p)
  ret i64 %r
}
define internal i64 @mixed_reader(ptr %a, ptr %b) noinline {
  %x = ptrtoint ptr %a to i64
  %y = ptrtoint ptr %b to i64
  %d = sub i64 %y, %x
  ret i64 %d
}
define i64 @mixed_equal(ptr %a) {
  %r = call i64 @mixed_reader(ptr %a, ptr %a)
  ret i64 %r
}
define i64 @mixed_different(ptr %a, ptr %b) {
  %r = call i64 @mixed_reader(ptr %a, ptr %b)
  ret i64 %r
}
define i64 @public_reader(ptr %a, ptr %b) noinline {
  %x = ptrtoint ptr %a to i64
  %y = ptrtoint ptr %b to i64
  %d = sub i64 %y, %x
  ret i64 %d
}
define i64 @public_equal(ptr %a) {
  %r = call i64 @public_reader(ptr %a, ptr %a)
  ret i64 %r
}
@published = global ptr @address_taken_reader
define internal i64 @address_taken_reader(ptr %a, ptr %b) noinline {
  %x = ptrtoint ptr %a to i64
  %y = ptrtoint ptr %b to i64
  %d = sub i64 %y, %x
  ret i64 %d
}
define i64 @address_taken_equal(ptr %a) {
  %r = call i64 @address_taken_reader(ptr %a, ptr %a)
  ret i64 %r
}
define internal i64 @tail_reader(ptr %a, ptr %b) noinline {
  %x = ptrtoint ptr %a to i64
  %y = ptrtoint ptr %b to i64
  %d = sub i64 %y, %x
  ret i64 %d
}
define i64 @tail_equal(ptr %a, ptr %b) {
  %r = musttail call i64 @tail_reader(ptr %a, ptr %a)
  ret i64 %r
}
define internal i64 @noalias_reader(ptr noalias %a, ptr %b) noinline {
  %x = ptrtoint ptr %a to i64
  %y = ptrtoint ptr %b to i64
  %d = sub i64 %y, %x
  ret i64 %d
}
define i64 @noalias_equal(ptr %a) {
  %r = call i64 @noalias_reader(ptr %a, ptr %a)
  ret i64 %r
}
define internal i64 @recursive_reader(ptr %a, ptr %b, i1 %again) noinline {
  br i1 %again, label %recurse, label %done
recurse:
  %r = call i64 @recursive_reader(ptr %a, ptr %b, i1 false)
  ret i64 %r
done:
  %x = ptrtoint ptr %a to i64
  %y = ptrtoint ptr %b to i64
  %d = sub i64 %y, %x
  ret i64 %d
}
define i64 @recursive_equal(ptr %a) {
  %r = call i64 @recursive_reader(ptr %a, ptr %a, i1 true)
  ret i64 %r
}
declare void @llvm.dbg.value(metadata, metadata, metadata)
define internal i64 @byval_reader(ptr byval(i64) %a, ptr byval(i64) %b) noinline {
  store i64 41, ptr %a
  %r = load i64, ptr %b
  ret i64 %r
}
define i64 @byval_equal(ptr %a) {
  %r = call i64 @byval_reader(ptr byval(i64) %a, ptr byval(i64) %a)
  ret i64 %r
}
define internal i64 @attributes_reader(ptr readonly %a, ptr %b) noinline {
  store i64 43, ptr %b
  %r = load i64, ptr %a
  ret i64 %r
}
define i64 @attributes_equal(ptr %a) {
  %r = call i64 @attributes_reader(ptr %a, ptr %a)
  ret i64 %r
}
define internal i64 @typed_reader(ptr %a, ptr %b, ptr %c) noinline !dbg !4 {
  call void @llvm.dbg.value(metadata ptr %a, metadata !11, metadata !DIExpression()), !dbg !14
  call void @llvm.dbg.value(metadata ptr %b, metadata !12, metadata !DIExpression()), !dbg !14
  call void @llvm.dbg.value(metadata ptr %c, metadata !13, metadata !DIExpression()), !dbg !14
  %x = ptrtoint ptr %a to i64, !dbg !14
  %y = ptrtoint ptr %b to i64, !dbg !14
  %d = sub i64 %y, %x, !dbg !14
  %v = load i64, ptr %c, !dbg !14
  %r = add i64 %d, %v, !dbg !14
  ret i64 %r, !dbg !14
}
define i64 @typed_equal(ptr %a, ptr %c) {
  %r = call i64 @typed_reader(ptr %a, ptr %a, ptr %c)
  ret i64 %r
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!2}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "compiler fixture", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "private-argument-equalities.ll", directory: "/")
!2 = !{i32 2, !"Debug Info Version", i32 3}
!4 = distinct !DISubprogram(name: "typed_reader", scope: !1, file: !1, line: 1, type: !5, scopeLine: 1, spFlags: DISPFlagDefinition | DISPFlagLocalToUnit, unit: !0, retainedNodes: !10)
!5 = !DISubroutineType(types: !6)
!6 = !{!7, !8, !8, !9}
!7 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)
!8 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!9 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !7, size: 64)
!10 = !{!11, !12, !13}
!11 = !DILocalVariable(name: "a", arg: 1, scope: !4, file: !1, line: 1, type: !8)
!12 = !DILocalVariable(name: "b", arg: 2, scope: !4, file: !1, line: 1, type: !8)
!13 = !DILocalVariable(name: "c", arg: 3, scope: !4, file: !1, line: 1, type: !9)
!14 = !DILocation(line: 2, scope: !4)
