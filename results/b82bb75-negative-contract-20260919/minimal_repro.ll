; ModuleID = 'fix.c'
source_filename = "fix.c"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"

%struct.wait_bucket = type { i64 }

@wait_table = internal global [256 x %struct.wait_bucket] zeroinitializer, align 8, !dbg !0
@llvm.compiler.used = appending global [2 x ptr] [ptr @program_entry, ptr @reject_stack_pointer_identity], section "llvm.metadata"

; Function Attrs: mustprogress nofree noinline norecurse nosync nounwind willreturn memory(read, inaccessiblemem: none)
define dso_local i64 @reject_stack_pointer_identity() #0 section "negative" !dbg !19 {
  %1 = alloca i64, align 8, !DIAssignID !23
  call void @llvm.dbg.assign(metadata i1 undef, metadata !22, metadata !DIExpression(), metadata !23, metadata ptr %1, metadata !DIExpression()), !dbg !24
  call void @llvm.lifetime.start.p0(i64 8, ptr nonnull %1) #5, !dbg !25
  store i64 0, ptr %1, align 8, !dbg !26, !tbaa !27, !DIAssignID !31
  call void @llvm.dbg.assign(metadata i64 0, metadata !22, metadata !DIExpression(), metadata !31, metadata ptr %1, metadata !DIExpression()), !dbg !24
  %2 = call fastcc ptr @pointer_bucket(ptr noundef nonnull %1), !dbg !32
  %3 = load i64, ptr %2, align 8, !dbg !33, !tbaa !34
  call void @llvm.lifetime.end.p0(i64 8, ptr nonnull %1) #5, !dbg !36
  ret i64 %3, !dbg !37
}

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #1

; Function Attrs: mustprogress nofree noinline norecurse nosync nounwind willreturn memory(none)
define internal fastcc nonnull ptr @pointer_bucket(ptr noundef %0) unnamed_addr #2 !dbg !38 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !44, metadata !DIExpression()), !dbg !46
  %2 = ptrtoint ptr %0 to i64, !dbg !47
  tail call void @llvm.dbg.value(metadata i64 %2, metadata !45, metadata !DIExpression()), !dbg !46
  %3 = mul i64 %2, 7046029254386353131, !dbg !48
  %4 = lshr i64 %3, 56, !dbg !49
  %5 = getelementptr inbounds [256 x %struct.wait_bucket], ptr @wait_table, i64 0, i64 %4, !dbg !50
  ret ptr %5, !dbg !51
}

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #1

; Function Attrs: mustprogress nofree noinline norecurse nosync nounwind willreturn memory(read, inaccessiblemem: none)
define dso_local i64 @program_entry(ptr noundef %0) #0 section "program" !dbg !52 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !57, metadata !DIExpression()), !dbg !58
  %2 = tail call fastcc i64 @consume_nonstack(ptr noundef %0), !dbg !59
  %3 = tail call i64 @reject_stack_pointer_identity(), !dbg !60
  %4 = add i64 %3, %2, !dbg !61
  ret i64 %4, !dbg !62
}

; Function Attrs: mustprogress nofree noinline norecurse nosync nounwind willreturn memory(read, inaccessiblemem: none)
define internal fastcc i64 @consume_nonstack(ptr noundef readonly %0) unnamed_addr #0 !dbg !63 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !65, metadata !DIExpression()), !dbg !66
  %2 = tail call fastcc ptr @pointer_bucket(ptr noundef %0), !dbg !67
  %3 = load i64, ptr %2, align 8, !dbg !68, !tbaa !34
  ret i64 %3, !dbg !69
}

; Function Attrs: mustprogress nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare void @llvm.dbg.assign(metadata, metadata, metadata, metadata, metadata, metadata) #3

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare void @llvm.dbg.value(metadata, metadata, metadata) #4

attributes #0 = { mustprogress nofree noinline norecurse nosync nounwind willreturn memory(read, inaccessiblemem: none) "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #1 = { mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #2 = { mustprogress nofree noinline norecurse nosync nounwind willreturn memory(none) "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #3 = { mustprogress nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #4 = { nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #5 = { nounwind }

!llvm.dbg.cu = !{!2}
!llvm.module.flags = !{!13, !14, !15, !16, !17}
!llvm.ident = !{!18}

!0 = !DIGlobalVariableExpression(var: !1, expr: !DIExpression())
!1 = distinct !DIGlobalVariable(name: "wait_table", scope: !2, file: !3, line: 2, type: !7, isLocal: true, isDefinition: true)
!2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
!3 = !DIFile(filename: "fix.c", directory: "/tmp/negchk", checksumkind: CSK_MD5, checksum: "3d0ccd6a8d8ab7d8b8c0283afaded7f7")
!4 = !{!5}
!5 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)
!6 = !{!0}
!7 = !DICompositeType(tag: DW_TAG_array_type, baseType: !8, size: 16384, elements: !11)
!8 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "wait_bucket", file: !3, line: 1, size: 64, elements: !9)
!9 = !{!10}
!10 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !8, file: !3, line: 1, baseType: !5, size: 64)
!11 = !{!12}
!12 = !DISubrange(count: 256)
!13 = !{i32 7, !"Dwarf Version", i32 5}
!14 = !{i32 2, !"Debug Info Version", i32 3}
!15 = !{i32 1, !"wchar_size", i32 4}
!16 = !{i32 7, !"frame-pointer", i32 2}
!17 = !{i32 7, !"debug-info-assignment-tracking", i1 true}
!18 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!19 = distinct !DISubprogram(name: "reject_stack_pointer_identity", scope: !3, file: !3, line: 18, type: !20, scopeLine: 18, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !21)
!20 = !DISubroutineType(types: !4)
!21 = !{!22}
!22 = !DILocalVariable(name: "local", scope: !19, file: !3, line: 19, type: !5)
!23 = distinct !DIAssignID()
!24 = !DILocation(line: 0, scope: !19)
!25 = !DILocation(line: 19, column: 3, scope: !19)
!26 = !DILocation(line: 19, column: 17, scope: !19)
!27 = !{!28, !28, i64 0}
!28 = !{!"long", !29, i64 0}
!29 = !{!"omnipotent char", !30, i64 0}
!30 = !{!"Simple C/C++ TBAA"}
!31 = distinct !DIAssignID()
!32 = !DILocation(line: 20, column: 10, scope: !19)
!33 = !DILocation(line: 20, column: 34, scope: !19)
!34 = !{!35, !28, i64 0}
!35 = !{!"wait_bucket", !28, i64 0}
!36 = !DILocation(line: 21, column: 1, scope: !19)
!37 = !DILocation(line: 20, column: 3, scope: !19)
!38 = distinct !DISubprogram(name: "pointer_bucket", scope: !3, file: !3, line: 5, type: !39, scopeLine: 5, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !43)
!39 = !DISubroutineType(types: !40)
!40 = !{!41, !42}
!41 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !8, size: 64)
!42 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!43 = !{!44, !45}
!44 = !DILocalVariable(name: "pointer", arg: 1, scope: !38, file: !3, line: 5, type: !42)
!45 = !DILocalVariable(name: "identity", scope: !38, file: !3, line: 6, type: !5)
!46 = !DILocation(line: 0, scope: !38)
!47 = !DILocation(line: 6, column: 28, scope: !38)
!48 = !DILocation(line: 7, column: 32, scope: !38)
!49 = !DILocation(line: 7, column: 57, scope: !38)
!50 = !DILocation(line: 7, column: 11, scope: !38)
!51 = !DILocation(line: 7, column: 3, scope: !38)
!52 = distinct !DISubprogram(name: "program_entry", scope: !3, file: !3, line: 24, type: !53, scopeLine: 24, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !56)
!53 = !DISubroutineType(types: !54)
!54 = !{!5, !55}
!55 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !5, size: 64)
!56 = !{!57}
!57 = !DILocalVariable(name: "state", arg: 1, scope: !52, file: !3, line: 24, type: !55)
!58 = !DILocation(line: 0, scope: !52)
!59 = !DILocation(line: 25, column: 10, scope: !52)
!60 = !DILocation(line: 25, column: 36, scope: !52)
!61 = !DILocation(line: 25, column: 34, scope: !52)
!62 = !DILocation(line: 25, column: 3, scope: !52)
!63 = distinct !DISubprogram(name: "consume_nonstack", scope: !3, file: !3, line: 12, type: !53, scopeLine: 12, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !64)
!64 = !{!65}
!65 = !DILocalVariable(name: "state", arg: 1, scope: !63, file: !3, line: 12, type: !55)
!66 = !DILocation(line: 0, scope: !63)
!67 = !DILocation(line: 13, column: 10, scope: !63)
!68 = !DILocation(line: 13, column: 33, scope: !63)
!69 = !DILocation(line: 13, column: 3, scope: !63)
