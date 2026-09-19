define dso_local i64 @reject_stack_pointer_identity() #4 section "negative" !dbg !121 {
  %1 = alloca i64, align 8, !DIAssignID !126
  call void @llvm.dbg.assign(metadata i1 undef, metadata !125, metadata !DIExpression(), metadata !126, metadata ptr %1, metadata !DIExpression()), !dbg !127
  call void @llvm.lifetime.start.p0(i64 8, ptr nonnull %1) #18, !dbg !128
  store i64 0, ptr %1, align 8, !dbg !129, !tbaa !130, !DIAssignID !132
  call void @llvm.dbg.assign(metadata i64 0, metadata !125, metadata !DIExpression(), metadata !132, metadata ptr %1, metadata !DIExpression()), !dbg !127
  tail call void @llvm.dbg.value(metadata ptr %1, metadata !133, metadata !DIExpression()), !dbg !140
  %2 = ptrtoint ptr %1 to i64, !dbg !142
  tail call void @llvm.dbg.value(metadata i64 %2, metadata !139, metadata !DIExpression()), !dbg !140
  %3 = mul i64 %2, 7046029254386353131, !dbg !143
  %4 = lshr i64 %3, 56, !dbg !144
  %5 = getelementptr inbounds [256 x %struct.wait_bucket], ptr @wait_table, i64 0, i64 %4, !dbg !145
  %6 = load i64, ptr %5, align 8, !dbg !146, !tbaa !147
  call void @llvm.lifetime.end.p0(i64 8, ptr nonnull %1) #18, !dbg !149
  ret i64 %6, !dbg !150
}