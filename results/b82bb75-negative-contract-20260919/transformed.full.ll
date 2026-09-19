; ModuleID = '/tmp/tmphazhui_s/transformed.ll'
source_filename = "/tmp/tmphazhui_s/origin.c"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"

%struct.wait_bucket = type { i64 }
%struct.backing_dev_info = type { [192 x i8], i32 }
%struct.inode = type { [288 x i8], i32, ptr, ptr }
%struct.local_fill = type { [4 x i64], [3 x i64] }
%struct.list_head = type { ptr, i64 }
%struct.dentry = type { i64, ptr, ptr, ptr, [120 x i8], %struct.node, ptr }
%struct.node = type { ptr }
%struct.local_wait = type { ptr, %struct.local_link }
%struct.local_link = type { ptr, ptr }
%struct.super_block = type { [24 x i8], %struct.list_head, ptr }
%struct.owner_operations = type { [48 x i8], i64 }

@__dentry_cache = dso_local local_unnamed_addr global ptr null, align 8, !dbg !0
@wait_table = dso_local global [256 x %struct.wait_bucket] zeroinitializer, align 8, !dbg !71
@llvm.compiler.used = appending global [12 x ptr] [ptr @exact_nonzero_stack_fill, ptr @exact_stack_fill, ptr @finish_progress, ptr @publish_waiter, ptr @reject_ambiguous_stack_fill, ptr @reject_dynamic_stack_fill, ptr @reject_misaligned_stack_fill, ptr @reject_mutable_backing, ptr @reject_non_multiple_stack_fill, ptr @reject_out_of_bounds_stack_fill, ptr @reject_stack_pointer_identity, ptr @reject_volatile_stack_fill], section "llvm.metadata"
@bounded_length_sink = internal global i64 0
@scalar_offsets = internal global [4 x i64] zeroinitializer
@pointer_base = internal global [4096 x i8] zeroinitializer
@__ebpfos_successor_mutable_arena_root = external global i8
@__ebpfos_successor_mutable_progress_arena_root = external global i8
@__ebpfos_successor_mutable_link_arena_root = external global i8
@__ebpfos_successor_mutable_propagation_arena_root = external global i8
@__ebpfos_successor_pointer_identity_arena_root_consume_inode_26 = external global i8
@__ebpfos_successor_member_pointer_arena_root_consume_inode_7 = external global i8
@__ebpfos_successor_member_pointer_arena_root_consume_inode_10 = external global i8

; Function Attrs: mustprogress nofree noinline norecurse nosync nounwind willreturn memory(readwrite, inaccessiblemem: none)
define dso_local void @reject_mutable_backing(ptr noundef %0) #0 section "negative" !dbg !86 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !90, metadata !DIExpression()), !dbg !92
  %2 = tail call fastcc ptr @inode_backing(ptr noundef %0), !dbg !93
  tail call void @llvm.dbg.value(metadata ptr %2, metadata !91, metadata !DIExpression()), !dbg !92
  %3 = icmp eq ptr %2, null, !dbg !94
  br i1 %3, label %8, label %4, !dbg !96

4:                                                ; preds = %1
  %5 = getelementptr inbounds %struct.backing_dev_info, ptr %2, i64 0, i32 1, !dbg !97
  %6 = load i32, ptr %5, align 4, !dbg !98, !tbaa !99
  %7 = or i32 %6, 2, !dbg !98
  store i32 %7, ptr %5, align 4, !dbg !98, !tbaa !99
  br label %8, !dbg !104

8:                                                ; preds = %4, %1
  ret void, !dbg !105
}

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare void @llvm.dbg.declare(metadata, metadata, metadata) #1

; Function Attrs: nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #2

; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: read)
define internal fastcc ptr @inode_backing(ptr noundef readonly %0) unnamed_addr #3 !dbg !106 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !110, metadata !DIExpression()), !dbg !111
  %2 = icmp eq ptr %0, null, !dbg !112
  br i1 %2, label %6, label %3, !dbg !114

3:                                                ; preds = %1
  %4 = getelementptr inbounds %struct.inode, ptr %0, i64 0, i32 2, !dbg !115
  %5 = load ptr, ptr %4, align 8, !dbg !115, !tbaa !116
  br label %6, !dbg !119

6:                                                ; preds = %3, %1
  %7 = phi ptr [ %5, %3 ], [ null, %1 ], !dbg !111
  ret ptr %7, !dbg !120
}

; Function Attrs: nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #2

; Function Attrs: mustprogress nofree noinline norecurse nosync nounwind willreturn memory(read, inaccessiblemem: none)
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

; Function Attrs: noinline nounwind optnone
define dso_local i64 @exact_stack_fill() #5 section "fill" !dbg !151 {
  %1 = alloca %struct.local_fill, align 8
  call void @llvm.lifetime.start.p0(i64 56, ptr %1) #18, !dbg !164
  call void @llvm.dbg.declare(metadata ptr %1, metadata !153, metadata !DIExpression()), !dbg !165
  %2 = getelementptr inbounds %struct.local_fill, ptr %1, i32 0, i32 1, !dbg !166
  %ebpfos.stack.fill.address = getelementptr i8, ptr %1, i64 32, !dbg !167
  store volatile i64 0, ptr %ebpfos.stack.fill.address, align 8, !dbg !167
  %ebpfos.stack.fill.address1 = getelementptr i8, ptr %1, i64 40, !dbg !167
  store volatile i64 0, ptr %ebpfos.stack.fill.address1, align 8, !dbg !167
  %ebpfos.stack.fill.address2 = getelementptr i8, ptr %1, i64 48, !dbg !167
  store volatile i64 0, ptr %ebpfos.stack.fill.address2, align 8, !dbg !167
  %3 = getelementptr inbounds %struct.local_fill, ptr %1, i32 0, i32 1, !dbg !168
  %4 = getelementptr inbounds [3 x i64], ptr %3, i64 0, i64 0, !dbg !169
  %5 = load i64, ptr %4, align 8, !dbg !169, !tbaa !130
  call void @llvm.lifetime.end.p0(i64 56, ptr %1) #18, !dbg !170
  ret i64 %5, !dbg !171
}

declare !dbg !172 dso_local void @__ebpfos_component_llvm_memset_p0_i64(ptr noundef, i8 noundef zeroext, i64 noundef, i1 noundef zeroext) local_unnamed_addr #6

; Function Attrs: noinline nounwind optnone
define dso_local i64 @exact_nonzero_stack_fill() #5 section "fill" !dbg !181 {
  %1 = alloca %struct.local_fill, align 8
  call void @llvm.lifetime.start.p0(i64 56, ptr %1) #18, !dbg !184
  call void @llvm.dbg.declare(metadata ptr %1, metadata !183, metadata !DIExpression()), !dbg !185
  %2 = getelementptr inbounds %struct.local_fill, ptr %1, i32 0, i32 1, !dbg !186
  %ebpfos.stack.fill.address = getelementptr i8, ptr %1, i64 32, !dbg !187
  store volatile i64 -6510615555426900571, ptr %ebpfos.stack.fill.address, align 8, !dbg !187
  %ebpfos.stack.fill.address1 = getelementptr i8, ptr %1, i64 40, !dbg !187
  store volatile i64 -6510615555426900571, ptr %ebpfos.stack.fill.address1, align 8, !dbg !187
  %ebpfos.stack.fill.address2 = getelementptr i8, ptr %1, i64 48, !dbg !187
  store volatile i64 -6510615555426900571, ptr %ebpfos.stack.fill.address2, align 8, !dbg !187
  %3 = getelementptr inbounds %struct.local_fill, ptr %1, i32 0, i32 1, !dbg !188
  %4 = getelementptr inbounds [3 x i64], ptr %3, i64 0, i64 0, !dbg !189
  %5 = load i64, ptr %4, align 8, !dbg !189, !tbaa !130
  call void @llvm.lifetime.end.p0(i64 56, ptr %1) #18, !dbg !190
  ret i64 %5, !dbg !191
}

; Function Attrs: noinline nounwind optnone
define dso_local void @reject_dynamic_stack_fill(i64 noundef %0) #5 section "negative" !dbg !192 {
  %2 = alloca i64, align 8
  %3 = alloca %struct.local_fill, align 8
  store i64 %0, ptr %2, align 8, !tbaa !130
  call void @llvm.dbg.declare(metadata ptr %2, metadata !196, metadata !DIExpression()), !dbg !198
  call void @llvm.lifetime.start.p0(i64 56, ptr %3) #18, !dbg !199
  call void @llvm.dbg.declare(metadata ptr %3, metadata !197, metadata !DIExpression()), !dbg !200
  %4 = getelementptr inbounds %struct.local_fill, ptr %3, i32 0, i32 1, !dbg !201
  %5 = load i64, ptr %2, align 8, !dbg !202, !tbaa !130
  call void @__ebpfos_component_llvm_memset_p0_i64(ptr noundef %4, i8 noundef zeroext 0, i64 noundef %5, i1 noundef zeroext false), !dbg !203
  call void @llvm.lifetime.end.p0(i64 56, ptr %3) #18, !dbg !204
  ret void, !dbg !204
}

; Function Attrs: noinline nounwind optnone
define dso_local void @reject_ambiguous_stack_fill(i1 noundef zeroext %0) #5 section "negative" !dbg !205 {
  %2 = alloca i8, align 1
  %3 = alloca %struct.local_fill, align 8
  %4 = alloca %struct.local_fill, align 8
  %5 = alloca ptr, align 8
  %6 = zext i1 %0 to i8
  store i8 %6, ptr %2, align 1, !tbaa !213
  call void @llvm.dbg.declare(metadata ptr %2, metadata !209, metadata !DIExpression()), !dbg !215
  call void @llvm.lifetime.start.p0(i64 56, ptr %3) #18, !dbg !216
  call void @llvm.dbg.declare(metadata ptr %3, metadata !210, metadata !DIExpression()), !dbg !217
  call void @llvm.lifetime.start.p0(i64 56, ptr %4) #18, !dbg !218
  call void @llvm.dbg.declare(metadata ptr %4, metadata !211, metadata !DIExpression()), !dbg !219
  call void @llvm.lifetime.start.p0(i64 8, ptr %5) #18, !dbg !220
  call void @llvm.dbg.declare(metadata ptr %5, metadata !212, metadata !DIExpression()), !dbg !221
  %7 = load i8, ptr %2, align 1, !dbg !222, !tbaa !213, !range !223, !noundef !224
  %8 = trunc i8 %7 to i1, !dbg !222
  br i1 %8, label %9, label %11, !dbg !222

9:                                                ; preds = %1
  %10 = getelementptr inbounds %struct.local_fill, ptr %4, i32 0, i32 1, !dbg !225
  br label %13, !dbg !222

11:                                               ; preds = %1
  %12 = getelementptr inbounds %struct.local_fill, ptr %3, i32 0, i32 1, !dbg !226
  br label %13, !dbg !222

13:                                               ; preds = %11, %9
  %14 = phi ptr [ %10, %9 ], [ %12, %11 ], !dbg !222
  store ptr %14, ptr %5, align 8, !dbg !221, !tbaa !227
  %15 = load ptr, ptr %5, align 8, !dbg !228, !tbaa !227
  call void @__ebpfos_component_llvm_memset_p0_i64(ptr noundef %15, i8 noundef zeroext 0, i64 noundef 24, i1 noundef zeroext false), !dbg !229
  call void @llvm.lifetime.end.p0(i64 8, ptr %5) #18, !dbg !230
  call void @llvm.lifetime.end.p0(i64 56, ptr %4) #18, !dbg !230
  call void @llvm.lifetime.end.p0(i64 56, ptr %3) #18, !dbg !230
  ret void, !dbg !230
}

; Function Attrs: noinline nounwind optnone
define dso_local void @reject_out_of_bounds_stack_fill() #5 section "negative" !dbg !231 {
  %1 = alloca %struct.local_fill, align 8
  call void @llvm.lifetime.start.p0(i64 56, ptr %1) #18, !dbg !236
  call void @llvm.dbg.declare(metadata ptr %1, metadata !235, metadata !DIExpression()), !dbg !237
  %2 = getelementptr inbounds i8, ptr %1, i64 48, !dbg !238
  call void @__ebpfos_component_llvm_memset_p0_i64(ptr noundef %2, i8 noundef zeroext 0, i64 noundef 16, i1 noundef zeroext false), !dbg !239
  call void @llvm.lifetime.end.p0(i64 56, ptr %1) #18, !dbg !240
  ret void, !dbg !240
}

; Function Attrs: noinline nounwind optnone
define dso_local void @reject_volatile_stack_fill() #5 section "negative" !dbg !241 {
  %1 = alloca %struct.local_fill, align 8
  call void @llvm.lifetime.start.p0(i64 56, ptr %1) #18, !dbg !244
  call void @llvm.dbg.declare(metadata ptr %1, metadata !243, metadata !DIExpression()), !dbg !245
  %2 = getelementptr inbounds %struct.local_fill, ptr %1, i32 0, i32 1, !dbg !246
  call void @__ebpfos_component_llvm_memset_p0_i64(ptr noundef %2, i8 noundef zeroext 0, i64 noundef 24, i1 noundef zeroext true), !dbg !247
  call void @llvm.lifetime.end.p0(i64 56, ptr %1) #18, !dbg !248
  ret void, !dbg !248
}

; Function Attrs: noinline nounwind optnone
define dso_local void @reject_misaligned_stack_fill() #5 section "negative" !dbg !249 {
  %1 = alloca %struct.local_fill, align 8
  call void @llvm.lifetime.start.p0(i64 56, ptr %1) #18, !dbg !252
  call void @llvm.dbg.declare(metadata ptr %1, metadata !251, metadata !DIExpression()), !dbg !253
  %2 = getelementptr inbounds i8, ptr %1, i64 33, !dbg !254
  call void @__ebpfos_component_llvm_memset_p0_i64(ptr noundef %2, i8 noundef zeroext 0, i64 noundef 16, i1 noundef zeroext false), !dbg !255
  call void @llvm.lifetime.end.p0(i64 56, ptr %1) #18, !dbg !256
  ret void, !dbg !256
}

; Function Attrs: noinline nounwind optnone
define dso_local void @reject_non_multiple_stack_fill() #5 section "negative" !dbg !257 {
  %1 = alloca %struct.local_fill, align 8
  call void @llvm.lifetime.start.p0(i64 56, ptr %1) #18, !dbg !260
  call void @llvm.dbg.declare(metadata ptr %1, metadata !259, metadata !DIExpression()), !dbg !261
  %2 = getelementptr inbounds %struct.local_fill, ptr %1, i32 0, i32 1, !dbg !262
  call void @__ebpfos_component_llvm_memset_p0_i64(ptr noundef %2, i8 noundef zeroext 0, i64 noundef 15, i1 noundef zeroext false), !dbg !263
  call void @llvm.lifetime.end.p0(i64 56, ptr %1) #18, !dbg !264
  ret void, !dbg !264
}

; Function Attrs: noinline nounwind
define dso_local ptr @publish_waiter(ptr noundef %0) #7 section "program" !dbg !265 {
  %2 = alloca %struct.list_head, align 8, !DIAssignID !271
  call void @llvm.dbg.assign(metadata i1 undef, metadata !270, metadata !DIExpression(), metadata !271, metadata ptr %2, metadata !DIExpression()), !dbg !272
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !269, metadata !DIExpression()), !dbg !272
  call void @llvm.lifetime.start.p0(i64 16, ptr nonnull %2) #18, !dbg !273
  call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(16) %2, i8 0, i64 16, i1 false), !dbg !274, !DIAssignID !275
  call void @llvm.dbg.assign(metadata i8 0, metadata !270, metadata !DIExpression(), metadata !275, metadata ptr %2, metadata !DIExpression()), !dbg !272
  %3 = getelementptr inbounds %struct.dentry, ptr %0, i64 0, i32 1, !dbg !276
  store ptr %2, ptr %3, align 8, !dbg !277, !tbaa !278
  %4 = call fastcc ptr @target(ptr noundef %0), !dbg !281
  call void @llvm.lifetime.end.p0(i64 16, ptr nonnull %2) #18, !dbg !282
  ret ptr %4, !dbg !283
}

; Function Attrs: nocallback nofree nounwind willreturn memory(argmem: write)
declare void @llvm.memset.p0.i64(ptr nocapture writeonly, i8, i64, i1 immarg) #8

; Function Attrs: nounwind
define internal fastcc ptr @target(ptr noundef %0) unnamed_addr #9 section "program" !dbg !284 {
  %2 = alloca %struct.local_wait, align 8, !DIAssignID !306
  call void @llvm.dbg.assign(metadata i1 undef, metadata !287, metadata !DIExpression(), metadata !306, metadata ptr %2, metadata !DIExpression()), !dbg !307
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !286, metadata !DIExpression()), !dbg !307
  call void @llvm.lifetime.start.p0(i64 24, ptr nonnull %2) #18, !dbg !308
  tail call void @llvm.dbg.value(metadata ptr %2, metadata !309, metadata !DIExpression()), !dbg !316
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !315, metadata !DIExpression()), !dbg !316
  store ptr %0, ptr %2, align 8, !dbg !318, !tbaa !319, !DIAssignID !322
  call void @llvm.dbg.assign(metadata ptr %0, metadata !287, metadata !DIExpression(DW_OP_LLVM_fragment, 0, 64), metadata !322, metadata ptr %2, metadata !DIExpression()), !dbg !307
  %3 = getelementptr inbounds %struct.local_wait, ptr %2, i64 0, i32 1, !dbg !323
  store ptr %3, ptr %3, align 8, !dbg !324, !tbaa !325, !DIAssignID !326
  call void @llvm.dbg.assign(metadata ptr %3, metadata !287, metadata !DIExpression(DW_OP_LLVM_fragment, 64, 64), metadata !326, metadata ptr %3, metadata !DIExpression()), !dbg !307
  %4 = getelementptr inbounds %struct.local_wait, ptr %2, i64 0, i32 1, i32 1, !dbg !327
  store ptr %3, ptr %4, align 8, !dbg !328, !tbaa !329, !DIAssignID !330
  call void @llvm.dbg.assign(metadata ptr %3, metadata !287, metadata !DIExpression(DW_OP_LLVM_fragment, 128, 64), metadata !330, metadata ptr %4, metadata !DIExpression()), !dbg !307
  %5 = getelementptr inbounds %struct.local_wait, ptr %2, i64 0, i32 1, !dbg !331
  %6 = load ptr, ptr %5, align 8, !dbg !333, !tbaa !325
  %7 = icmp eq ptr %6, %5, !dbg !334
  br i1 %7, label %8, label %11, !dbg !335

8:                                                ; preds = %1
  %9 = load i64, ptr %0, align 8, !dbg !336, !tbaa !337
  %10 = or i64 %9, 8, !dbg !336
  store i64 %10, ptr %0, align 8, !dbg !336, !tbaa !337
  br label %11, !dbg !338

11:                                               ; preds = %8, %1
  %12 = getelementptr inbounds %struct.dentry, ptr %0, i64 0, i32 2, !dbg !339
  %13 = load ptr, ptr %12, align 8, !dbg !339, !tbaa !340
  tail call void @llvm.dbg.value(metadata ptr %13, metadata !297, metadata !DIExpression()), !dbg !307
  call fastcc void @drop_inode(ptr noundef %0), !dbg !341
  %14 = load i64, ptr %0, align 8, !dbg !342, !tbaa !337
  %15 = and i64 %14, 4, !dbg !344
  %16 = icmp eq i64 %15, 0, !dbg !344
  br i1 %16, label %20, label %17, !dbg !345

17:                                               ; preds = %11
  %18 = getelementptr inbounds %struct.dentry, ptr %0, i64 0, i32 3, !dbg !346
  %19 = load ptr, ptr %18, align 8, !dbg !346, !tbaa !347
  %ebpfos.raw.successor.pointer1 = ptrtoint ptr %19 to i64
  %ebpfos.linked.object.arena.offset = sub i64 %ebpfos.raw.successor.pointer1, -1879048192
  %ebpfos.linked.object.outside.arena = icmp ugt i64 %ebpfos.linked.object.arena.offset, 33554384
  br i1 %ebpfos.linked.object.outside.arena, label %20, label %ebpfos.linked.object.valid

20:                                               ; preds = %ebpfos.linked.object.valid, %17, %11
  %21 = getelementptr inbounds %struct.dentry, ptr %0, i64 0, i32 5, !dbg !348
  %22 = load ptr, ptr %21, align 8, !dbg !349, !tbaa !350
  %ebpfos.initial.object.base = getelementptr i8, ptr %22, i64 -152, !dbg !351
  %ebpfos.initial.object = call ptr @__ebpfos_bpf_rdonly_cast_dentry(ptr %ebpfos.initial.object.base, i32 901), !dbg !351
  tail call void @llvm.dbg.value(metadata ptr %22, metadata !298, metadata !DIExpression()), !dbg !307
  tail call void @llvm.dbg.value(metadata i64 0, metadata !299, metadata !DIExpression()), !dbg !307
  %23 = getelementptr inbounds %struct.dentry, ptr %0, i64 0, i32 1, !dbg !351
  %24 = load ptr, ptr %23, align 8, !dbg !351, !tbaa !278
  tail call void @llvm.dbg.value(metadata ptr %24, metadata !300, metadata !DIExpression()), !dbg !307
  tail call void @llvm.dbg.value(metadata i64 0, metadata !299, metadata !DIExpression()), !dbg !307
  %ebpfos.raw.successor.pointer2 = ptrtoint ptr %24 to i64, !dbg !352
  %ebpfos.initial.arena.offset = sub i64 %ebpfos.raw.successor.pointer2, -1879048192, !dbg !352
  %25 = icmp eq ptr %24, null, !dbg !352
  %ebpfos.pointer.outside.arena = icmp ugt i64 %ebpfos.initial.arena.offset, 33554416, !dbg !352
  %ebpfos.pointer.invalid = or i1 %25, %ebpfos.pointer.outside.arena, !dbg !352
  %ebpfos.initial.mutable.object = getelementptr i8, ptr @__ebpfos_successor_mutable_arena_root, i64 %ebpfos.initial.arena.offset, !dbg !352
  br i1 %ebpfos.pointer.invalid, label %26, label %29, !dbg !352

26:                                               ; preds = %29, %20
  %27 = phi i64 [ 0, %20 ], [ %33, %29 ], !dbg !307
  tail call void @llvm.dbg.value(metadata ptr %22, metadata !298, metadata !DIExpression()), !dbg !307
  tail call void @llvm.dbg.value(metadata i64 %27, metadata !299, metadata !DIExpression()), !dbg !307
  %28 = icmp eq ptr %22, null, !dbg !353
  br i1 %28, label %39, label %35, !dbg !353

29:                                               ; preds = %ebpfos.pointer.progress, %20
  %ebpfos.pointer.carried = phi i64 [ %33, %ebpfos.pointer.progress ], [ 0, %20 ]
  %ebpfos.pointer.carried6 = phi i32 [ 1, %20 ], [ %ebpfos.pointer.chain.budget.next, %ebpfos.pointer.progress ]
  %ebpfos.pointer.object = phi ptr [ %ebpfos.progress.mutable.object, %ebpfos.pointer.progress ], [ %ebpfos.initial.mutable.object, %20 ]
  tail call void @llvm.dbg.value(metadata i64 %ebpfos.pointer.carried, metadata !299, metadata !DIExpression()), !dbg !307
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.pointer.object, metadata !300, metadata !DIExpression()), !dbg !307
  %30 = load ptr, ptr %ebpfos.pointer.object, align 8, !dbg !354, !tbaa !355
  tail call void @llvm.dbg.value(metadata ptr %30, metadata !301, metadata !DIExpression()), !dbg !357
  %31 = getelementptr inbounds %struct.list_head, ptr %ebpfos.pointer.object, i64 0, i32 1, !dbg !358
  %32 = load i64, ptr %31, align 8, !dbg !358, !tbaa !359
  %33 = add i64 %32, %ebpfos.pointer.carried, !dbg !360
  tail call void @llvm.dbg.value(metadata i64 %33, metadata !299, metadata !DIExpression()), !dbg !307
  store i64 %33, ptr %31, align 8, !dbg !361, !tbaa !359
  tail call void @llvm.dbg.value(metadata ptr %30, metadata !300, metadata !DIExpression()), !dbg !307
  %ebpfos.raw.successor.pointer3 = ptrtoint ptr %30 to i64, !dbg !352
  %ebpfos.progress.arena.offset = sub i64 %ebpfos.raw.successor.pointer3, -1879048192, !dbg !352
  %34 = icmp eq ptr %30, null, !dbg !352
  %ebpfos.pointer.outside.arena4 = icmp ugt i64 %ebpfos.progress.arena.offset, 33554416, !dbg !352
  %ebpfos.pointer.invalid5 = or i1 %34, %ebpfos.pointer.outside.arena4, !dbg !352
  %ebpfos.pointer.chain.budget.next = sub i32 %ebpfos.pointer.carried6, 1, !dbg !352
  %ebpfos.pointer.chain.exhausted = icmp eq i32 %ebpfos.pointer.chain.budget.next, 0, !dbg !352
  %ebpfos.pointer.chain.stop = or i1 %ebpfos.pointer.invalid5, %ebpfos.pointer.chain.exhausted, !dbg !352
  br i1 %ebpfos.pointer.chain.stop, label %26, label %ebpfos.pointer.progress, !dbg !352, !llvm.loop !362

35:                                               ; preds = %ebpfos.pointer.progress10, %26
  %ebpfos.pointer.carried11 = phi i32 [ 1, %26 ], [ %ebpfos.pointer.chain.budget.next7, %ebpfos.pointer.progress10 ]
  %ebpfos.pointer.object12 = phi ptr [ %ebpfos.progress.object, %ebpfos.pointer.progress10 ], [ %ebpfos.initial.object, %26 ]
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.pointer.object12, metadata !298, metadata !DIExpression()), !dbg !307
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.pointer.object12, metadata !303, metadata !DIExpression()), !dbg !366
  %36 = load i64, ptr %ebpfos.pointer.object12, align 8, !dbg !367, !tbaa !337
  tail call void @llvm.dbg.value(metadata i64 %36, metadata !299, metadata !DIExpression()), !dbg !307
  %ebpfos.progress.field = getelementptr i8, ptr %ebpfos.pointer.object12, i64 152, !dbg !368
  %37 = load ptr, ptr %ebpfos.progress.field, align 8, !dbg !368, !tbaa !369
  tail call void @llvm.dbg.value(metadata ptr %37, metadata !305, metadata !DIExpression()), !dbg !366
  store ptr %37, ptr %21, align 8, !dbg !370, !tbaa !350
  tail call void @llvm.dbg.value(metadata ptr %37, metadata !298, metadata !DIExpression()), !dbg !307
  %38 = icmp eq ptr %37, null, !dbg !353
  %ebpfos.pointer.chain.budget.next7 = sub i32 %ebpfos.pointer.carried11, 1, !dbg !353
  %ebpfos.pointer.chain.exhausted8 = icmp eq i32 %ebpfos.pointer.chain.budget.next7, 0, !dbg !353
  %ebpfos.pointer.chain.stop9 = or i1 %38, %ebpfos.pointer.chain.exhausted8, !dbg !353
  br i1 %ebpfos.pointer.chain.stop9, label %39, label %ebpfos.pointer.progress10, !dbg !353, !llvm.loop !371

39:                                               ; preds = %35, %26
  %40 = phi i64 [ %27, %26 ], [ %36, %35 ], !dbg !307
  %ebpfos.raw.successor.pointer = ptrtoint ptr %13 to i64, !dbg !373
  %ebpfos.returned.progress.arena.offset = sub i64 %ebpfos.raw.successor.pointer, -1879048192, !dbg !373
  %ebpfos.returned.progress.outside.arena = icmp ugt i64 %ebpfos.returned.progress.arena.offset, 33554264, !dbg !373
  br i1 %ebpfos.returned.progress.outside.arena, label %46, label %ebpfos.returned.progress.cast, !dbg !373

41:                                               ; preds = %ebpfos.returned.progress.cast
  %42 = load i64, ptr %ebpfos.returned.progress.mutable.object, align 8, !dbg !374, !tbaa !337
  %43 = or i64 %42, 2, !dbg !374
  store i64 %43, ptr %ebpfos.returned.progress.mutable.object, align 8, !dbg !374, !tbaa !337
  %44 = icmp eq i64 %40, 0, !dbg !375
  %45 = select i1 %44, ptr null, ptr %ebpfos.returned.progress.mutable.object, !dbg !375
  br label %46, !dbg !376

46:                                               ; preds = %ebpfos.returned.progress.cast, %41, %39
  %ebpfos.progress.expanded.phi = phi ptr [ %45, %41 ], [ null, %39 ], [ null, %ebpfos.returned.progress.cast ], !dbg !307
  call void @llvm.lifetime.end.p0(i64 24, ptr nonnull %2) #18, !dbg !377
  ret ptr %ebpfos.progress.expanded.phi, !dbg !377

ebpfos.returned.progress.cast:                    ; preds = %39
  %ebpfos.returned.progress.mutable.object = getelementptr i8, ptr @__ebpfos_successor_mutable_progress_arena_root, i64 %ebpfos.returned.progress.arena.offset, !dbg !373
  %ebpfos.returned.progress.is.root = icmp eq ptr %ebpfos.returned.progress.mutable.object, %0, !dbg !373
  br i1 %ebpfos.returned.progress.is.root, label %46, label %41, !dbg !373

ebpfos.linked.object.valid:                       ; preds = %17
  %ebpfos.linked.mutable.object = getelementptr i8, ptr @__ebpfos_successor_mutable_link_arena_root, i64 %ebpfos.linked.object.arena.offset
  %47 = getelementptr inbounds %struct.super_block, ptr %ebpfos.linked.mutable.object, i64 0, i32 1, !dbg !378
  call fastcc void @touch_owner(ptr noundef nonnull %47), !dbg !379
  br label %20, !dbg !379

ebpfos.pointer.progress:                          ; preds = %29
  %ebpfos.progress.mutable.object = getelementptr i8, ptr @__ebpfos_successor_mutable_arena_root, i64 %ebpfos.progress.arena.offset, !dbg !352
  br label %29, !dbg !352

ebpfos.pointer.progress10:                        ; preds = %35
  %ebpfos.progress.object.base = getelementptr i8, ptr %37, i64 -152, !dbg !368
  %ebpfos.progress.object = call ptr @__ebpfos_bpf_rdonly_cast_dentry(ptr %ebpfos.progress.object.base, i32 901), !dbg !368
  br label %35, !dbg !368
}

; Function Attrs: noinline nounwind
define dso_local noundef ptr @finish_progress(ptr noundef %0) #7 section "program" !dbg !380 {
  %2 = alloca %struct.local_wait, align 8, !DIAssignID !383
  %ebpfos.progress.termination.slot = alloca ptr, align 8, !dbg !384
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !382, metadata !DIExpression()), !dbg !385
  br label %3, !dbg !384

3:                                                ; preds = %target.exit, %1
  %ebpfos.progress.budget = phi i32 [ 256, %1 ], [ %ebpfos.progress.budget.next, %target.exit ]
  %4 = phi ptr [ %0, %1 ], [ %ebpfos.progress.expanded.phi.i, %target.exit ]
  tail call void @llvm.dbg.value(metadata ptr %4, metadata !382, metadata !DIExpression()), !dbg !385
  tail call void @llvm.dbg.value(metadata ptr %4, metadata !386, metadata !DIExpression()), !dbg !391
  %5 = load i64, ptr %4, align 8, !dbg !393, !tbaa !337
  %6 = icmp ne i64 %5, 0, !dbg !394
  store volatile ptr %4, ptr %ebpfos.progress.termination.slot, align 8, !dbg !384
  %ebpfos.progress.termination.loaded = load volatile ptr, ptr %ebpfos.progress.termination.slot, align 8, !dbg !384
  %ebpfos.progress.termination.visible = icmp ne ptr %ebpfos.progress.termination.loaded, null, !dbg !384
  %ebpfos.progress.termination.condition = and i1 %6, %ebpfos.progress.termination.visible, !dbg !384
  %ebpfos.progress.budget.available = icmp ne i32 %ebpfos.progress.budget, 0, !dbg !384
  %ebpfos.progress.termination.bounded = and i1 %ebpfos.progress.termination.condition, %ebpfos.progress.budget.available, !dbg !384
  br i1 %ebpfos.progress.termination.bounded, label %7, label %53, !dbg !384

7:                                                ; preds = %3
  call void @llvm.dbg.assign(metadata i1 undef, metadata !287, metadata !DIExpression(), metadata !383, metadata ptr %2, metadata !DIExpression()), !dbg !395
  tail call void @llvm.dbg.value(metadata ptr %4, metadata !286, metadata !DIExpression()), !dbg !395
  call void @llvm.lifetime.start.p0(i64 24, ptr nonnull %2) #18, !dbg !398
  tail call void @llvm.dbg.value(metadata ptr %2, metadata !309, metadata !DIExpression()), !dbg !399
  tail call void @llvm.dbg.value(metadata ptr %4, metadata !315, metadata !DIExpression()), !dbg !399
  store ptr %4, ptr %2, align 8, !dbg !401, !tbaa !319
  %8 = getelementptr inbounds %struct.local_wait, ptr %2, i64 0, i32 1, !dbg !402
  store ptr %8, ptr %8, align 8, !dbg !403, !tbaa !325
  %9 = getelementptr inbounds %struct.local_wait, ptr %2, i64 0, i32 1, i32 1, !dbg !404
  store ptr %8, ptr %9, align 8, !dbg !405, !tbaa !329
  %10 = getelementptr inbounds %struct.local_wait, ptr %2, i64 0, i32 1, !dbg !406
  %11 = load ptr, ptr %10, align 8, !dbg !407, !tbaa !325
  %12 = icmp eq ptr %11, %10, !dbg !408
  br i1 %12, label %13, label %16, !dbg !409

13:                                               ; preds = %7
  %14 = load i64, ptr %4, align 8, !dbg !410, !tbaa !337
  %15 = or i64 %14, 8, !dbg !410
  store i64 %15, ptr %4, align 8, !dbg !410, !tbaa !337
  br label %16, !dbg !411

16:                                               ; preds = %13, %7
  %17 = getelementptr inbounds %struct.dentry, ptr %4, i64 0, i32 2, !dbg !412
  %18 = load ptr, ptr %17, align 8, !dbg !412, !tbaa !340
  tail call void @llvm.dbg.value(metadata ptr %18, metadata !297, metadata !DIExpression()), !dbg !395
  call fastcc void @drop_inode(ptr noundef %4), !dbg !413
  %19 = load i64, ptr %4, align 8, !dbg !414, !tbaa !337
  %20 = and i64 %19, 4, !dbg !415
  %21 = icmp eq i64 %20, 0, !dbg !415
  br i1 %21, label %25, label %22, !dbg !416

22:                                               ; preds = %16
  %23 = getelementptr inbounds %struct.dentry, ptr %4, i64 0, i32 3, !dbg !417
  %24 = load ptr, ptr %23, align 8, !dbg !417, !tbaa !347
  %ebpfos.raw.successor.pointer1.i = ptrtoint ptr %24 to i64
  %ebpfos.linked.object.arena.offset.i = sub i64 %ebpfos.raw.successor.pointer1.i, -1879048192
  %ebpfos.linked.object.outside.arena.i = icmp ugt i64 %ebpfos.linked.object.arena.offset.i, 33554384
  br i1 %ebpfos.linked.object.outside.arena.i, label %25, label %ebpfos.linked.object.valid.i

25:                                               ; preds = %ebpfos.linked.object.valid.i, %22, %16
  %26 = getelementptr inbounds %struct.dentry, ptr %4, i64 0, i32 5, !dbg !418
  %27 = load ptr, ptr %26, align 8, !dbg !419, !tbaa !350
  %ebpfos.initial.object.base.i = getelementptr i8, ptr %27, i64 -152, !dbg !420
  %ebpfos.initial.object.i = call ptr @__ebpfos_bpf_rdonly_cast_dentry(ptr %ebpfos.initial.object.base.i, i32 901) #18, !dbg !420
  tail call void @llvm.dbg.value(metadata ptr %27, metadata !298, metadata !DIExpression()), !dbg !395
  tail call void @llvm.dbg.value(metadata i64 0, metadata !299, metadata !DIExpression()), !dbg !395
  %28 = getelementptr inbounds %struct.dentry, ptr %4, i64 0, i32 1, !dbg !420
  %29 = load ptr, ptr %28, align 8, !dbg !420, !tbaa !278
  tail call void @llvm.dbg.value(metadata ptr %29, metadata !300, metadata !DIExpression()), !dbg !395
  tail call void @llvm.dbg.value(metadata i64 0, metadata !299, metadata !DIExpression()), !dbg !395
  %ebpfos.raw.successor.pointer2.i = ptrtoint ptr %29 to i64, !dbg !421
  %ebpfos.initial.arena.offset.i = sub i64 %ebpfos.raw.successor.pointer2.i, -1879048192, !dbg !421
  %30 = icmp eq ptr %29, null, !dbg !421
  %ebpfos.pointer.outside.arena.i = icmp ugt i64 %ebpfos.initial.arena.offset.i, 33554416, !dbg !421
  %ebpfos.initial.mutable.object.i = getelementptr i8, ptr @__ebpfos_successor_mutable_arena_root, i64 %ebpfos.initial.arena.offset.i, !dbg !421
  br i1 %ebpfos.pointer.outside.arena.i, label %31, label %34, !dbg !421

31:                                               ; preds = %34, %25
  %32 = phi i64 [ 0, %25 ], [ %38, %34 ], !dbg !395
  tail call void @llvm.dbg.value(metadata ptr %27, metadata !298, metadata !DIExpression()), !dbg !395
  tail call void @llvm.dbg.value(metadata i64 %32, metadata !299, metadata !DIExpression()), !dbg !395
  %33 = icmp eq ptr %27, null, !dbg !422
  br i1 %33, label %44, label %40, !dbg !422

34:                                               ; preds = %ebpfos.pointer.progress.i, %25
  %ebpfos.pointer.carried.i = phi i64 [ %38, %ebpfos.pointer.progress.i ], [ 0, %25 ]
  %ebpfos.pointer.carried6.i = phi i32 [ 1, %25 ], [ %ebpfos.pointer.chain.budget.next.i, %ebpfos.pointer.progress.i ]
  %ebpfos.pointer.object.i = phi ptr [ %ebpfos.progress.mutable.object.i, %ebpfos.pointer.progress.i ], [ %ebpfos.initial.mutable.object.i, %25 ]
  tail call void @llvm.dbg.value(metadata i64 %ebpfos.pointer.carried.i, metadata !299, metadata !DIExpression()), !dbg !395
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.pointer.object.i, metadata !300, metadata !DIExpression()), !dbg !395
  %35 = load ptr, ptr %ebpfos.pointer.object.i, align 8, !dbg !423, !tbaa !355
  tail call void @llvm.dbg.value(metadata ptr %35, metadata !301, metadata !DIExpression()), !dbg !424
  %36 = getelementptr inbounds %struct.list_head, ptr %ebpfos.pointer.object.i, i64 0, i32 1, !dbg !425
  %37 = load i64, ptr %36, align 8, !dbg !425, !tbaa !359
  %38 = add i64 %37, %ebpfos.pointer.carried.i, !dbg !426
  tail call void @llvm.dbg.value(metadata i64 %38, metadata !299, metadata !DIExpression()), !dbg !395
  store i64 %38, ptr %36, align 8, !dbg !427, !tbaa !359
  tail call void @llvm.dbg.value(metadata ptr %35, metadata !300, metadata !DIExpression()), !dbg !395
  %ebpfos.raw.successor.pointer3.i = ptrtoint ptr %35 to i64, !dbg !421
  %ebpfos.progress.arena.offset.i = sub i64 %ebpfos.raw.successor.pointer3.i, -1879048192, !dbg !421
  %39 = icmp eq ptr %35, null, !dbg !421
  %ebpfos.pointer.outside.arena4.i = icmp ugt i64 %ebpfos.progress.arena.offset.i, 33554416, !dbg !421
  %ebpfos.pointer.chain.budget.next.i = sub i32 %ebpfos.pointer.carried6.i, 1, !dbg !421
  %ebpfos.pointer.chain.exhausted.i = icmp eq i32 %ebpfos.pointer.chain.budget.next.i, 0, !dbg !421
  %ebpfos.pointer.chain.stop.i = or i1 %ebpfos.pointer.outside.arena4.i, %ebpfos.pointer.chain.exhausted.i, !dbg !421
  br i1 %ebpfos.pointer.chain.stop.i, label %31, label %ebpfos.pointer.progress.i, !dbg !421, !llvm.loop !428

40:                                               ; preds = %ebpfos.pointer.progress10.i, %31
  %ebpfos.pointer.carried11.i = phi i32 [ 1, %31 ], [ %ebpfos.pointer.chain.budget.next7.i, %ebpfos.pointer.progress10.i ]
  %ebpfos.pointer.object12.i = phi ptr [ %ebpfos.progress.object.i, %ebpfos.pointer.progress10.i ], [ %ebpfos.initial.object.i, %31 ]
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.pointer.object12.i, metadata !298, metadata !DIExpression()), !dbg !395
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.pointer.object12.i, metadata !303, metadata !DIExpression()), !dbg !430
  %41 = load i64, ptr %ebpfos.pointer.object12.i, align 8, !dbg !431, !tbaa !337
  tail call void @llvm.dbg.value(metadata i64 %41, metadata !299, metadata !DIExpression()), !dbg !395
  %ebpfos.progress.field.i = getelementptr i8, ptr %ebpfos.pointer.object12.i, i64 152, !dbg !432
  %42 = load ptr, ptr %ebpfos.progress.field.i, align 8, !dbg !432, !tbaa !369
  tail call void @llvm.dbg.value(metadata ptr %42, metadata !305, metadata !DIExpression()), !dbg !430
  store ptr %42, ptr %26, align 8, !dbg !433, !tbaa !350
  tail call void @llvm.dbg.value(metadata ptr %42, metadata !298, metadata !DIExpression()), !dbg !395
  %43 = icmp eq ptr %42, null, !dbg !422
  %ebpfos.pointer.chain.budget.next7.i = sub i32 %ebpfos.pointer.carried11.i, 1, !dbg !422
  %ebpfos.pointer.chain.exhausted8.i = icmp eq i32 %ebpfos.pointer.chain.budget.next7.i, 0, !dbg !422
  %ebpfos.pointer.chain.stop9.i = or i1 %43, %ebpfos.pointer.chain.exhausted8.i, !dbg !422
  br i1 %ebpfos.pointer.chain.stop9.i, label %44, label %ebpfos.pointer.progress10.i, !dbg !422, !llvm.loop !434

44:                                               ; preds = %40, %31
  %45 = phi i64 [ %32, %31 ], [ %41, %40 ], !dbg !395
  %ebpfos.raw.successor.pointer.i = ptrtoint ptr %18 to i64, !dbg !436
  %ebpfos.returned.progress.arena.offset.i = sub i64 %ebpfos.raw.successor.pointer.i, -1879048192, !dbg !436
  %ebpfos.returned.progress.outside.arena.i = icmp ugt i64 %ebpfos.returned.progress.arena.offset.i, 33554264, !dbg !436
  br i1 %ebpfos.returned.progress.outside.arena.i, label %target.exit, label %ebpfos.returned.progress.cast.i, !dbg !436

46:                                               ; preds = %ebpfos.returned.progress.cast.i
  %47 = load i64, ptr %ebpfos.returned.progress.mutable.object.i, align 8, !dbg !437, !tbaa !337
  %48 = or i64 %47, 2, !dbg !437
  store i64 %48, ptr %ebpfos.returned.progress.mutable.object.i, align 8, !dbg !437, !tbaa !337
  %49 = icmp eq i64 %45, 0, !dbg !438
  %50 = select i1 %49, ptr null, ptr %ebpfos.returned.progress.mutable.object.i, !dbg !438
  br label %target.exit, !dbg !439

ebpfos.returned.progress.cast.i:                  ; preds = %44
  %ebpfos.returned.progress.mutable.object.i = getelementptr i8, ptr @__ebpfos_successor_mutable_progress_arena_root, i64 %ebpfos.returned.progress.arena.offset.i, !dbg !436
  %ebpfos.returned.progress.is.root.i = icmp eq ptr %ebpfos.returned.progress.mutable.object.i, %4, !dbg !436
  br i1 %ebpfos.returned.progress.is.root.i, label %target.exit, label %46, !dbg !436

ebpfos.linked.object.valid.i:                     ; preds = %22
  %ebpfos.linked.mutable.object.i = getelementptr i8, ptr @__ebpfos_successor_mutable_link_arena_root, i64 %ebpfos.linked.object.arena.offset.i
  %51 = getelementptr inbounds %struct.super_block, ptr %ebpfos.linked.mutable.object.i, i64 0, i32 1, !dbg !440
  call fastcc void @touch_owner(ptr noundef nonnull %51), !dbg !441
  br label %25, !dbg !441

ebpfos.pointer.progress.i:                        ; preds = %34
  %ebpfos.progress.mutable.object.i = getelementptr i8, ptr @__ebpfos_successor_mutable_arena_root, i64 %ebpfos.progress.arena.offset.i, !dbg !421
  br label %34, !dbg !421

ebpfos.pointer.progress10.i:                      ; preds = %40
  %ebpfos.progress.object.base.i = getelementptr i8, ptr %42, i64 -152, !dbg !432
  %ebpfos.progress.object.i = call ptr @__ebpfos_bpf_rdonly_cast_dentry(ptr %ebpfos.progress.object.base.i, i32 901) #18, !dbg !432
  br label %40, !dbg !432

target.exit:                                      ; preds = %44, %46, %ebpfos.returned.progress.cast.i
  %ebpfos.progress.expanded.phi.i = phi ptr [ %50, %46 ], [ null, %44 ], [ null, %ebpfos.returned.progress.cast.i ], !dbg !395
  call void @llvm.lifetime.end.p0(i64 24, ptr nonnull %2) #18, !dbg !442
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.progress.expanded.phi.i, metadata !382, metadata !DIExpression()), !dbg !385
  %52 = icmp eq ptr %ebpfos.progress.expanded.phi.i, null, !dbg !443
  %ebpfos.progress.budget.next = sub i32 %ebpfos.progress.budget, 1, !dbg !445
  br i1 %52, label %53, label %3, !dbg !445, !llvm.loop !446

53:                                               ; preds = %target.exit, %3
  %54 = phi ptr [ null, %target.exit ], [ %4, %3 ], !dbg !385
  ret ptr %54, !dbg !448
}

; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: write)
define internal fastcc void @init_local_wait(ptr noundef %0, ptr noundef %1) unnamed_addr #10 !dbg !310 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !309, metadata !DIExpression()), !dbg !449
  tail call void @llvm.dbg.value(metadata ptr %1, metadata !315, metadata !DIExpression()), !dbg !449
  store ptr %1, ptr %0, align 8, !dbg !450, !tbaa !319
  %3 = getelementptr inbounds %struct.local_wait, ptr %0, i64 0, i32 1, !dbg !451
  store ptr %3, ptr %3, align 8, !dbg !452, !tbaa !325
  %4 = getelementptr inbounds %struct.local_wait, ptr %0, i64 0, i32 1, i32 1, !dbg !453
  store ptr %3, ptr %4, align 8, !dbg !454, !tbaa !329
  ret void, !dbg !455
}

; Function Attrs: noinline nounwind
define internal fastcc void @drop_inode(ptr nocapture noundef readonly %0) unnamed_addr #7 !dbg !456 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !460, metadata !DIExpression()), !dbg !462
  %2 = getelementptr inbounds %struct.dentry, ptr %0, i64 0, i32 6, !dbg !463
  %3 = load ptr, ptr %2, align 8, !dbg !463, !tbaa !464
  %ebpfos.raw.successor.pointer = ptrtoint ptr %3 to i64
  %ebpfos.propagated.object.arena.offset = sub i64 %ebpfos.raw.successor.pointer, -1879048192
  %ebpfos.propagated.object.outside.arena = icmp ugt i64 %ebpfos.propagated.object.arena.offset, 33554120
  br i1 %ebpfos.propagated.object.outside.arena, label %ebpfos.propagated.object.invalid, label %ebpfos.propagated.object.valid

ebpfos.propagated.object.valid:                   ; preds = %1
  %ebpfos.propagated.mutable.object = getelementptr i8, ptr @__ebpfos_successor_mutable_propagation_arena_root, i64 %ebpfos.propagated.object.arena.offset
  tail call void @llvm.dbg.value(metadata ptr %3, metadata !461, metadata !DIExpression()), !dbg !462
  %4 = getelementptr inbounds %struct.inode, ptr %ebpfos.propagated.mutable.object, i64 0, i32 1, !dbg !465
  %5 = load i32, ptr %4, align 8, !dbg !466, !tbaa !467
  %6 = or i32 %5, 1, !dbg !466
  store i32 %6, ptr %4, align 8, !dbg !466, !tbaa !467
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.propagated.mutable.object, metadata !468, metadata !DIExpression()), !dbg !474
  %7 = icmp eq ptr %ebpfos.propagated.mutable.object, null, !dbg !476
  br i1 %7, label %8, label %9, !dbg !478

8:                                                ; preds = %ebpfos.member.pointer.valid.i, %9, %ebpfos.propagated.object.valid
  tail call void @__ebpfos_koperation_test_fail() #18, !dbg !479
  unreachable, !dbg !481

9:                                                ; preds = %ebpfos.propagated.object.valid
  %10 = getelementptr inbounds %struct.inode, ptr %ebpfos.propagated.mutable.object, i64 0, i32 3, !dbg !482
  %11 = load ptr, ptr %10, align 8, !dbg !482, !tbaa !483
  %ebpfos.raw.successor.pointer.i = ptrtoint ptr %11 to i64
  %ebpfos.member.pointer.arena.offset.i = sub i64 %ebpfos.raw.successor.pointer.i, -1879048192
  %ebpfos.member.pointer.outside.arena.i = icmp ugt i64 %ebpfos.member.pointer.arena.offset.i, 33554384
  br i1 %ebpfos.member.pointer.outside.arena.i, label %8, label %ebpfos.member.pointer.valid.i

12:                                               ; preds = %ebpfos.member.pointer.valid4.i
  %13 = getelementptr inbounds %struct.super_block, ptr %ebpfos.member.mutable.object.i, i64 0, i32 1, !dbg !484
  tail call fastcc void @touch_owner(ptr noundef nonnull %13), !dbg !486
  br label %14, !dbg !486

14:                                               ; preds = %ebpfos.member.pointer.valid4.i, %12
  %15 = getelementptr inbounds %struct.owner_operations, ptr %ebpfos.member.mutable.object5.i, i64 0, i32 1, !dbg !487
  %16 = load i64, ptr %15, align 8, !dbg !487, !tbaa !488
  %17 = load i32, ptr %50, align 8, !dbg !490, !tbaa !467
  %18 = trunc i64 %16 to i32, !dbg !490
  %19 = or i32 %17, %18, !dbg !490
  store i32 %19, ptr %50, align 8, !dbg !490, !tbaa !467
  %ebpfos.identity.raw.pointer.i = ptrtoint ptr %50 to i64, !dbg !491
  %ebpfos.identity.arena.offset.i = sub i64 %ebpfos.identity.raw.pointer.i, ptrtoint (ptr @__ebpfos_successor_pointer_identity_arena_root_consume_inode_26 to i64), !dbg !491
  %ebpfos.identity.canonical.address.i = add i64 %ebpfos.identity.arena.offset.i, -1879048192, !dbg !491
  %ebpfos.identity.pointer.token.i = inttoptr i64 %ebpfos.identity.canonical.address.i to ptr, !dbg !491
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.identity.pointer.token.i, metadata !133, metadata !DIExpression()), !dbg !492
  tail call void @llvm.dbg.value(metadata i64 %ebpfos.identity.canonical.address.i, metadata !139, metadata !DIExpression()), !dbg !492
  %20 = mul i64 %ebpfos.identity.canonical.address.i, 7046029254386353131, !dbg !494
  %21 = lshr i64 %20, 56, !dbg !495
  %22 = getelementptr inbounds [256 x %struct.wait_bucket], ptr @wait_table, i64 0, i64 %21, !dbg !496
  %23 = load i64, ptr %22, align 8, !dbg !497, !tbaa !147
  %24 = trunc i64 %23 to i32, !dbg !498
  %25 = or i32 %19, %24, !dbg !498
  store i32 %25, ptr %50, align 8, !dbg !498, !tbaa !467
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.propagated.mutable.object, metadata !110, metadata !DIExpression()), !dbg !499
  %26 = icmp eq ptr %ebpfos.propagated.mutable.object, null, !dbg !501
  br i1 %26, label %inode_backing.exit.i, label %27, !dbg !502

27:                                               ; preds = %14
  %28 = getelementptr inbounds %struct.inode, ptr %ebpfos.propagated.mutable.object, i64 0, i32 2, !dbg !503
  %29 = load ptr, ptr %28, align 8, !dbg !503, !tbaa !116
  br label %inode_backing.exit.i, !dbg !504

inode_backing.exit.i:                             ; preds = %27, %14
  %30 = phi ptr [ %29, %27 ], [ null, %14 ], !dbg !499
  %ebpfos.readonly.return.i = call ptr @__ebpfos_bpf_rdonly_cast_return_consume_inode_30_backing_dev_info(ptr %30, i32 2296) #18, !dbg !505
  tail call void @llvm.dbg.value(metadata ptr %30, metadata !473, metadata !DIExpression()), !dbg !474
  %31 = icmp eq ptr %ebpfos.readonly.return.i, null, !dbg !505
  br i1 %31, label %36, label %32, !dbg !507

32:                                               ; preds = %inode_backing.exit.i
  %33 = getelementptr inbounds %struct.backing_dev_info, ptr %ebpfos.readonly.return.i, i64 0, i32 1, !dbg !508
  %34 = load i32, ptr %33, align 4, !dbg !508, !tbaa !99
  %35 = or i32 %34, %25, !dbg !509
  store i32 %35, ptr %50, align 8, !dbg !509, !tbaa !467
  br label %36, !dbg !510

36:                                               ; preds = %32, %inode_backing.exit.i
  %37 = load i32, ptr %50, align 8, !dbg !511, !tbaa !467
  %38 = or i32 %37, 6, !dbg !511
  store i32 %38, ptr %50, align 8, !dbg !511, !tbaa !467
  br label %39, !dbg !512

39:                                               ; preds = %settle_inode.exit, %36
  %ebpfos.mutable.retry.budget.i = phi i32 [ 256, %36 ], [ %ebpfos.mutable.retry.next.i, %settle_inode.exit ], !dbg !513
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.propagated.mutable.object, metadata !514, metadata !DIExpression()), !dbg !519
  %40 = getelementptr inbounds %struct.inode, ptr %ebpfos.propagated.mutable.object, i64 0, i32 1, !dbg !521
  %41 = load i32, ptr %40, align 8, !dbg !521, !tbaa !467
  %42 = and i32 %41, 4, !dbg !523
  %43 = icmp ne i32 %42, 0, !dbg !523
  br i1 %43, label %44, label %settle_inode.exit, !dbg !524

44:                                               ; preds = %39
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.propagated.mutable.object, metadata !525, metadata !DIExpression()), !dbg !528
  %45 = getelementptr inbounds %struct.inode, ptr %ebpfos.propagated.mutable.object, i64 0, i32 1, !dbg !530
  %46 = load i32, ptr %45, align 8, !dbg !531, !tbaa !467
  %47 = and i32 %46, -5, !dbg !531
  store i32 %47, ptr %45, align 8, !dbg !531, !tbaa !467
  br label %settle_inode.exit, !dbg !532

settle_inode.exit:                                ; preds = %39, %44
  %ebpfos.mutable.retry.available.i = icmp ne i32 %ebpfos.mutable.retry.budget.i, 0, !dbg !512
  %ebpfos.mutable.retry.decremented.i = sub i32 %ebpfos.mutable.retry.budget.i, 1, !dbg !512
  %ebpfos.mutable.retry.next.i = select i1 %ebpfos.mutable.retry.available.i, i32 %ebpfos.mutable.retry.decremented.i, i32 0, !dbg !512
  %ebpfos.mutable.retry.condition.i = and i1 %43, %ebpfos.mutable.retry.available.i, !dbg !512
  br i1 %ebpfos.mutable.retry.condition.i, label %39, label %consume_inode.exit, !dbg !512, !llvm.loop !533

ebpfos.member.pointer.valid.i:                    ; preds = %9
  %ebpfos.member.mutable.object.i = getelementptr i8, ptr @__ebpfos_successor_member_pointer_arena_root_consume_inode_7, i64 %ebpfos.member.pointer.arena.offset.i
  tail call void @llvm.dbg.value(metadata ptr %11, metadata !471, metadata !DIExpression()), !dbg !474
  %48 = getelementptr inbounds %struct.super_block, ptr %ebpfos.member.mutable.object.i, i64 0, i32 2, !dbg !535
  %49 = load volatile ptr, ptr %48, align 8, !dbg !535, !tbaa !536
  %ebpfos.raw.successor.pointer1.i = ptrtoint ptr %49 to i64
  %ebpfos.member.pointer.arena.offset2.i = sub i64 %ebpfos.raw.successor.pointer1.i, -1879048192
  %ebpfos.member.pointer.outside.arena3.i = icmp ugt i64 %ebpfos.member.pointer.arena.offset2.i, 33554376
  br i1 %ebpfos.member.pointer.outside.arena3.i, label %8, label %ebpfos.member.pointer.valid4.i

ebpfos.member.pointer.valid4.i:                   ; preds = %ebpfos.member.pointer.valid.i
  %ebpfos.member.mutable.object5.i = getelementptr i8, ptr @__ebpfos_successor_member_pointer_arena_root_consume_inode_10, i64 %ebpfos.member.pointer.arena.offset2.i
  tail call void @llvm.dbg.value(metadata ptr %49, metadata !472, metadata !DIExpression()), !dbg !474
  %50 = getelementptr inbounds %struct.inode, ptr %ebpfos.propagated.mutable.object, i64 0, i32 1, !dbg !538
  %51 = load i32, ptr %50, align 8, !dbg !538, !tbaa !467
  %52 = and i32 %51, 1, !dbg !539
  %53 = icmp eq i32 %52, 0, !dbg !539
  br i1 %53, label %14, label %12, !dbg !540

consume_inode.exit:                               ; preds = %settle_inode.exit
  ret void, !dbg !541

ebpfos.propagated.object.invalid:                 ; preds = %1
  ret void
}

; Function Attrs: mustprogress nofree noinline norecurse nosync nounwind willreturn memory(argmem: readwrite)
define internal fastcc void @touch_owner(ptr nocapture noundef %0) unnamed_addr #11 !dbg !542 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !546, metadata !DIExpression()), !dbg !547
  %2 = getelementptr inbounds %struct.list_head, ptr %0, i64 0, i32 1, !dbg !548
  %3 = load i64, ptr %2, align 8, !dbg !549, !tbaa !359
  %4 = or i64 %3, 1, !dbg !549
  store i64 %4, ptr %2, align 8, !dbg !549, !tbaa !359
  ret void, !dbg !550
}

; Function Attrs: nounwind
define internal fastcc void @consume_inode(ptr noundef %0) unnamed_addr #9 !dbg !469 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !468, metadata !DIExpression()), !dbg !551
  %2 = icmp eq ptr %0, null, !dbg !552
  br i1 %2, label %3, label %4, !dbg !553

3:                                                ; preds = %ebpfos.member.pointer.valid, %4, %1
  tail call void @__ebpfos_koperation_test_fail() #18, !dbg !554
  unreachable, !dbg !555

4:                                                ; preds = %1
  %5 = getelementptr inbounds %struct.inode, ptr %0, i64 0, i32 3, !dbg !556
  %6 = load ptr, ptr %5, align 8, !dbg !556, !tbaa !483
  %ebpfos.raw.successor.pointer = ptrtoint ptr %6 to i64
  %ebpfos.member.pointer.arena.offset = sub i64 %ebpfos.raw.successor.pointer, -1879048192
  %ebpfos.member.pointer.outside.arena = icmp ugt i64 %ebpfos.member.pointer.arena.offset, 33554384
  br i1 %ebpfos.member.pointer.outside.arena, label %3, label %ebpfos.member.pointer.valid

7:                                                ; preds = %ebpfos.member.pointer.valid4
  %8 = getelementptr inbounds %struct.super_block, ptr %ebpfos.member.mutable.object, i64 0, i32 1, !dbg !557
  tail call fastcc void @touch_owner(ptr noundef nonnull %8), !dbg !558
  br label %9, !dbg !558

9:                                                ; preds = %ebpfos.member.pointer.valid4, %7
  %10 = getelementptr inbounds %struct.owner_operations, ptr %ebpfos.member.mutable.object5, i64 0, i32 1, !dbg !559
  %11 = load i64, ptr %10, align 8, !dbg !559, !tbaa !488
  %12 = load i32, ptr %46, align 8, !dbg !560, !tbaa !467
  %13 = trunc i64 %11 to i32, !dbg !560
  %14 = or i32 %12, %13, !dbg !560
  store i32 %14, ptr %46, align 8, !dbg !560, !tbaa !467
  %ebpfos.identity.raw.pointer = ptrtoint ptr %46 to i64, !dbg !561
  %ebpfos.identity.arena.offset = sub i64 %ebpfos.identity.raw.pointer, ptrtoint (ptr @__ebpfos_successor_pointer_identity_arena_root_consume_inode_26 to i64), !dbg !561
  %ebpfos.identity.canonical.address = add i64 %ebpfos.identity.arena.offset, -1879048192, !dbg !561
  %ebpfos.identity.pointer.token = inttoptr i64 %ebpfos.identity.canonical.address to ptr, !dbg !561
  tail call void @llvm.dbg.value(metadata ptr %ebpfos.identity.pointer.token, metadata !133, metadata !DIExpression()), !dbg !562
  tail call void @llvm.dbg.value(metadata i64 %ebpfos.identity.canonical.address, metadata !139, metadata !DIExpression()), !dbg !562
  %15 = mul i64 %ebpfos.identity.canonical.address, 7046029254386353131, !dbg !564
  %16 = lshr i64 %15, 56, !dbg !565
  %17 = getelementptr inbounds [256 x %struct.wait_bucket], ptr @wait_table, i64 0, i64 %16, !dbg !566
  %18 = load i64, ptr %17, align 8, !dbg !567, !tbaa !147
  %19 = trunc i64 %18 to i32, !dbg !568
  %20 = or i32 %14, %19, !dbg !568
  store i32 %20, ptr %46, align 8, !dbg !568, !tbaa !467
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !110, metadata !DIExpression()), !dbg !569
  %21 = icmp eq ptr %0, null, !dbg !571
  br i1 %21, label %inode_backing.exit, label %22, !dbg !572

22:                                               ; preds = %9
  %23 = getelementptr inbounds %struct.inode, ptr %0, i64 0, i32 2, !dbg !573
  %24 = load ptr, ptr %23, align 8, !dbg !573, !tbaa !116
  br label %inode_backing.exit, !dbg !574

inode_backing.exit:                               ; preds = %9, %22
  %25 = phi ptr [ %24, %22 ], [ null, %9 ], !dbg !569
  %ebpfos.readonly.return = call ptr @__ebpfos_bpf_rdonly_cast_return_consume_inode_30_backing_dev_info(ptr %25, i32 2296), !dbg !575
  tail call void @llvm.dbg.value(metadata ptr %25, metadata !473, metadata !DIExpression()), !dbg !551
  %26 = icmp eq ptr %ebpfos.readonly.return, null, !dbg !575
  br i1 %26, label %31, label %27, !dbg !576

27:                                               ; preds = %inode_backing.exit
  %28 = getelementptr inbounds %struct.backing_dev_info, ptr %ebpfos.readonly.return, i64 0, i32 1, !dbg !577
  %29 = load i32, ptr %28, align 4, !dbg !577, !tbaa !99
  %30 = or i32 %29, %20, !dbg !578
  store i32 %30, ptr %46, align 8, !dbg !578, !tbaa !467
  br label %31, !dbg !579

31:                                               ; preds = %27, %inode_backing.exit
  %32 = load i32, ptr %46, align 8, !dbg !580, !tbaa !467
  %33 = or i32 %32, 6, !dbg !580
  store i32 %33, ptr %46, align 8, !dbg !580, !tbaa !467
  br label %34, !dbg !581

34:                                               ; preds = %settle_inode.exit, %31
  %ebpfos.mutable.retry.budget = phi i32 [ 256, %31 ], [ %ebpfos.mutable.retry.next, %settle_inode.exit ], !dbg !582
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !514, metadata !DIExpression()), !dbg !583
  %35 = getelementptr inbounds %struct.inode, ptr %0, i64 0, i32 1, !dbg !585
  %36 = load i32, ptr %35, align 8, !dbg !585, !tbaa !467
  %37 = and i32 %36, 4, !dbg !586
  %38 = icmp ne i32 %37, 0, !dbg !586
  br i1 %38, label %39, label %settle_inode.exit, !dbg !587

39:                                               ; preds = %34
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !525, metadata !DIExpression()), !dbg !588
  %40 = getelementptr inbounds %struct.inode, ptr %0, i64 0, i32 1, !dbg !590
  %41 = load i32, ptr %40, align 8, !dbg !591, !tbaa !467
  %42 = and i32 %41, -5, !dbg !591
  store i32 %42, ptr %40, align 8, !dbg !591, !tbaa !467
  br label %settle_inode.exit, !dbg !592

settle_inode.exit:                                ; preds = %34, %39
  %ebpfos.mutable.retry.available = icmp ne i32 %ebpfos.mutable.retry.budget, 0, !dbg !581
  %ebpfos.mutable.retry.decremented = sub i32 %ebpfos.mutable.retry.budget, 1, !dbg !581
  %ebpfos.mutable.retry.next = select i1 %ebpfos.mutable.retry.available, i32 %ebpfos.mutable.retry.decremented, i32 0, !dbg !581
  %ebpfos.mutable.retry.condition = and i1 %38, %ebpfos.mutable.retry.available, !dbg !581
  br i1 %ebpfos.mutable.retry.condition, label %34, label %43, !dbg !581, !llvm.loop !593

43:                                               ; preds = %settle_inode.exit
  ret void, !dbg !595

ebpfos.member.pointer.valid:                      ; preds = %4
  %ebpfos.member.mutable.object = getelementptr i8, ptr @__ebpfos_successor_member_pointer_arena_root_consume_inode_7, i64 %ebpfos.member.pointer.arena.offset
  tail call void @llvm.dbg.value(metadata ptr %6, metadata !471, metadata !DIExpression()), !dbg !551
  %44 = getelementptr inbounds %struct.super_block, ptr %ebpfos.member.mutable.object, i64 0, i32 2, !dbg !596
  %45 = load volatile ptr, ptr %44, align 8, !dbg !596, !tbaa !536
  %ebpfos.raw.successor.pointer1 = ptrtoint ptr %45 to i64
  %ebpfos.member.pointer.arena.offset2 = sub i64 %ebpfos.raw.successor.pointer1, -1879048192
  %ebpfos.member.pointer.outside.arena3 = icmp ugt i64 %ebpfos.member.pointer.arena.offset2, 33554376
  br i1 %ebpfos.member.pointer.outside.arena3, label %3, label %ebpfos.member.pointer.valid4

ebpfos.member.pointer.valid4:                     ; preds = %ebpfos.member.pointer.valid
  %ebpfos.member.mutable.object5 = getelementptr i8, ptr @__ebpfos_successor_member_pointer_arena_root_consume_inode_10, i64 %ebpfos.member.pointer.arena.offset2
  tail call void @llvm.dbg.value(metadata ptr %45, metadata !472, metadata !DIExpression()), !dbg !551
  %46 = getelementptr inbounds %struct.inode, ptr %0, i64 0, i32 1, !dbg !597
  %47 = load i32, ptr %46, align 8, !dbg !597, !tbaa !467
  %48 = and i32 %47, 1, !dbg !598
  %49 = icmp eq i32 %48, 0, !dbg !598
  br i1 %49, label %9, label %7, !dbg !599
}

declare !dbg !600 dso_local void @__ebpfos_koperation_test_fail() local_unnamed_addr #6

; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: readwrite)
define internal fastcc void @mark_inode_state(ptr nocapture noundef %0) unnamed_addr #12 !dbg !526 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !525, metadata !DIExpression()), !dbg !601
  %2 = getelementptr inbounds %struct.inode, ptr %0, i64 0, i32 1, !dbg !602
  %3 = load i32, ptr %2, align 8, !dbg !603, !tbaa !467
  %4 = and i32 %3, -5, !dbg !603
  store i32 %4, ptr %2, align 8, !dbg !603, !tbaa !467
  ret void, !dbg !604
}

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare void @llvm.dbg.assign(metadata, metadata, metadata, metadata, metadata, metadata) #1

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare void @llvm.dbg.value(metadata, metadata, metadata) #1

declare i64 @strlen(ptr)

declare i32 @bad_strlen_i32(ptr)

; Function Attrs: allocsize(0)
declare ptr @source_size_allocator(i64, i32, i32, i64) #13

; Function Attrs: allocsize(1)
declare noalias ptr @index_one_allocator(i32, i64) #14

; Function Attrs: allocsize(0,1)
declare noalias ptr @product_allocator(i64, i64) #15

declare ptr @uncontracted_allocator(i64, i32, i32, i64)

declare void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr, ptr, i64, i1)

declare void @bad_component_memcpy(ptr, ptr, i32, i1)

declare void @bounded_intervening_effect()

declare void @delay_once(i64)

declare void @__ebpfos_koperation_a91ebb3a4a6283bb102dc9149110052335d5fb24cf2033a0995b949851c865bb()

declare i64 @__ebpfos_koperation_abababababababababababababababababababababababababababababababab(i64)

define internal void @nested_countdown_body(i64 %value) {
entry:
  call void @delay_once(i64 %value)
  ret void
}

define i64 @exact_nested_countdown_inline(i64 %limit) {
entry:
  br label %outer

outer:                                            ; preds = %inner.exit, %entry
  %outer.index = phi i64 [ 0, %entry ], [ %outer.next, %inner.exit ]
  br label %inner

inner:                                            ; preds = %inner, %outer
  %remaining = phi i64 [ 100, %outer ], [ %decremented, %inner ]
  %decremented = add nsw i64 %remaining, -1
  call void @delay_once(i64 4295000)
  %exhausted = icmp eq i64 %decremented, 0
  br i1 %exhausted, label %inner.exit, label %inner, !llvm.loop !605

inner.exit:                                       ; preds = %inner
  %outer.next = add nuw i64 %outer.index, 1
  %done = icmp uge i64 %outer.next, %limit
  br i1 %done, label %exit, label %outer, !llvm.loop !605

exit:                                             ; preds = %inner.exit
  ret i64 %outer.next
}

define void @exact_constant_countdown() {
entry:
  br label %loop

loop:                                             ; preds = %loop, %entry
  %remaining = phi i64 [ 100, %entry ], [ %decremented, %loop ]
  %decremented = add nsw i64 %remaining, -1
  call void @delay_once(i64 4295000)
  %exhausted = icmp eq i64 %decremented, 0
  br i1 %exhausted, label %exit, label %loop, !llvm.loop !605

exit:                                             ; preds = %loop
  ret void
}

define ptr @exact_loaded_scalar_pointer_offset(i64 %index) {
entry:
  %slot = getelementptr [4 x i64], ptr @scalar_offsets, i64 0, i64 %index
  %offset = load i64, ptr %slot, align 8
  %address = add i64 %offset, ptrtoint (ptr @pointer_base to i64)
  %pointer = inttoptr i64 %address to ptr
  ret ptr %pointer
}

define ptr @exact_bounded_field_pointer_traversal(ptr %start, i64 %limit) {
entry:
  br label %loop

loop:                                             ; preds = %loop, %entry
  %current = phi ptr [ %start, %entry ], [ %next, %loop ]
  %index = phi i64 [ 0, %entry ], [ %incremented, %loop ]
  %next.slot = getelementptr inbounds { [4 x i64], ptr }, ptr %current, i64 0, i32 1
  %next = load ptr, ptr %next.slot, align 8
  %incremented = add nuw i64 %index, 1
  %not.null = icmp ne ptr %next, null
  %within.limit = icmp ult i64 %incremented, %limit
  %continue = and i1 %not.null, %within.limit
  br i1 %continue, label %loop, label %exit, !llvm.loop !605

exit:                                             ; preds = %loop
  ret ptr %next
}

define i64 @exact_koperation_induction(i64 %mask) {
entry:
  br label %loop

loop:                                             ; preds = %loop, %entry
  %induction = phi i64 [ 0, %entry ], [ %normalized, %loop ]
  %remaining = shl i64 -1, %induction
  %bounded = and i64 %remaining, %mask
  %progress = call i64 @__ebpfos_koperation_abababababababababababababababababababababababababababababababab(i64 %bounded)
  %incremented = add i64 %progress, 1
  %normalized = and i64 %incremented, 4294967295
  %exhausted = icmp ugt i64 %normalized, 3
  br i1 %exhausted, label %exit, label %loop, !llvm.loop !605

exit:                                             ; preds = %loop
  ret i64 0
}

define ptr @reject_out_of_bounds_field_pointer_traversal(ptr %start, i64 %limit) {
entry:
  br label %loop

loop:                                             ; preds = %loop, %entry
  %current = phi ptr [ %start, %entry ], [ %next, %loop ]
  %index = phi i64 [ 0, %entry ], [ %incremented, %loop ]
  %next.slot = getelementptr inbounds i8, ptr %current, i64 40
  %next = load ptr, ptr %next.slot, align 8
  %incremented = add nuw i64 %index, 1
  %not.null = icmp ne ptr %next, null
  %within.limit = icmp ult i64 %incremented, %limit
  %continue = and i1 %not.null, %within.limit
  br i1 %continue, label %loop, label %exit, !llvm.loop !605

exit:                                             ; preds = %loop
  ret ptr %next
}

define ptr @exact_bounded_scalar_offset(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @exact_index_one(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call ptr @index_one_allocator(i32 0, i64 %size)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @exact_call_attribute(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @uncontracted_allocator(i64 %size, i32 0, i32 -1, i64 0) #13
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_signature_mismatch(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @source_size_allocator(i64 %size, i64 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_product(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @product_allocator(i64 %size, i64 1)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_conflicting_contract(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @index_one_allocator(i32 0, i64 %size) #13
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_source_mismatch(ptr %source, ptr %other) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %other, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_destination_mismatch(ptr %source, ptr %other) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %other, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_nonzero_store(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 1, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_volatile_store(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store volatile i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_uncontracted_allocator(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @uncontracted_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_missing_noalias(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_extra_length_use(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  store i64 %len, ptr @bounded_length_sink, align 8
  %dst = call noalias ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_intervening_instruction(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  call void @bounded_intervening_effect()
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_length_signature(ptr %source) {
entry:
  %short = call i32 @bad_strlen_i32(ptr %source)
  %len = zext i32 %short to i64
  %size = add i64 %len, 1
  %dst = call noalias ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr %dst, ptr %source, i64 %len, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define ptr @reject_bounded_copy_signature(ptr %source) {
entry:
  %len = call i64 @strlen(ptr %source)
  %size = add i64 %len, 1
  %dst = call noalias ptr @source_size_allocator(i64 %size, i32 0, i32 -1, i64 0)
  %is_null = icmp eq ptr %dst, null
  br i1 %is_null, label %failure, label %success

success:                                          ; preds = %entry
  %short_copy = trunc i64 %len to i32
  call void @bad_component_memcpy(ptr %dst, ptr %source, i32 %short_copy, i1 false)
  %end = getelementptr i8, ptr %dst, i64 %len
  store i8 0, ptr %end, align 1
  br label %done

failure:                                          ; preds = %entry
  br label %done

done:                                             ; preds = %failure, %success
  %result = phi ptr [ null, %failure ], [ %dst, %success ]
  ret ptr %result
}

define i64 @exact_stack_copy(ptr align 16 %source) {
entry:
  %local = alloca %struct.local_fill, align 16
  %slice = getelementptr inbounds %struct.local_fill, ptr %local, i64 0, i32 1
  call void @llvm.memcpy.p0.p0.i64(ptr align 16 %slice, ptr align 16 %source, i64 24, i1 false)
  %result = load i64, ptr %slice, align 16
  ret i64 %result
}

define i64 @exact_full_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @llvm.memcpy.p0.p0.i64(ptr align 8 %local, ptr align 8 %source, i64 24, i1 false)
  %result = load i64, ptr %local, align 8
  ret i64 %result
}

define void @reject_dynamic_stack_copy(ptr align 8 %source, i64 %length) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 %local, ptr align 8 %source, i64 %length, i1 false)
  ret void
}

define void @reject_ambiguous_stack_copy(ptr align 8 %source, i1 %choose) {
entry:
  %left = alloca [3 x i64], align 8
  %right = alloca [3 x i64], align 8
  %destination = select i1 %choose, ptr %left, ptr %right
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 %destination, ptr align 8 %source, i64 24, i1 false)
  ret void
}

define void @reject_out_of_bounds_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca %struct.local_fill, align 8
  %destination = getelementptr inbounds i8, ptr %local, i64 48
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 %destination, ptr align 8 %source, i64 16, i1 false)
  ret void
}

define void @reject_volatile_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 %local, ptr align 8 %source, i64 24, i1 true)
  ret void
}

define void @reject_misaligned_destination_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca %struct.local_fill, align 8
  %destination = getelementptr inbounds i8, ptr %local, i64 33
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 1 %destination, ptr align 8 %source, i64 16, i1 false)
  ret void
}

define void @reject_misaligned_source_stack_copy(ptr align 4 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 %local, ptr align 4 %source, i64 24, i1 false)
  ret void
}

define void @reject_non_multiple_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 %local, ptr align 8 %source, i64 15, i1 false)
  ret void
}

define void @reject_zero_stack_copy(ptr align 8 %source) {
entry:
  %local = alloca [3 x i64], align 8
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 %local, ptr align 8 %source, i64 0, i1 false)
  ret void
}

define void @exact_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @llvm.memcpy.p0.p0.i64(ptr align 16 dereferenceable(32) %destination, ptr align 8 dereferenceable(16) %source, i64 16, i1 false)
  ret void
}

define void @reject_dynamic_aligned_copy(ptr %destination, ptr %source, i64 %length) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 dereferenceable(24) %destination, ptr align 8 dereferenceable(24) %source, i64 %length, i1 false)
  ret void
}

define void @reject_oversized_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 dereferenceable(520) %destination, ptr align 8 dereferenceable(520) %source, i64 520, i1 false)
  ret void
}

define void @reject_volatile_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 dereferenceable(24) %destination, ptr align 8 dereferenceable(24) %source, i64 24, i1 true)
  ret void
}

define void @reject_misaligned_destination_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 4 dereferenceable(24) %destination, ptr align 8 dereferenceable(24) %source, i64 24, i1 false)
  ret void
}

define void @reject_misaligned_source_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 dereferenceable(24) %destination, ptr align 4 dereferenceable(24) %source, i64 24, i1 false)
  ret void
}

define void @reject_short_destination_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 dereferenceable(16) %destination, ptr align 8 dereferenceable(24) %source, i64 24, i1 false)
  ret void
}

define void @reject_short_source_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 dereferenceable(24) %destination, ptr align 8 dereferenceable(16) %source, i64 24, i1 false)
  ret void
}

define void @reject_missing_destination_dereferenceable_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 %destination, ptr align 8 dereferenceable(24) %source, i64 24, i1 false)
  ret void
}

define void @reject_missing_source_dereferenceable_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 dereferenceable(24) %destination, ptr align 8 %source, i64 24, i1 false)
  ret void
}

define void @reject_non_multiple_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 dereferenceable(15) %destination, ptr align 8 dereferenceable(15) %source, i64 15, i1 false)
  ret void
}

define void @reject_zero_aligned_copy(ptr %destination, ptr %source) {
entry:
  call void @__ebpfos_component_llvm_memcpy_p0_p0_i64(ptr align 8 dereferenceable(8) %destination, ptr align 8 dereferenceable(8) %source, i64 0, i1 false)
  ret void
}

; Function Attrs: noreturn
define void @exact_terminal_effect() #16 {
entry:
  br label %loop

loop:                                             ; preds = %loop, %entry
  call void @__ebpfos_koperation_a91ebb3a4a6283bb102dc9149110052335d5fb24cf2033a0995b949851c865bb()
  br label %loop
}

; Function Attrs: noreturn
define void @exact_terminal_sink(i1 %condition) #16 {
entry:
  br label %header

header:                                           ; preds = %latch, %entry
  br i1 %condition, label %left, label %right

left:                                             ; preds = %header
  call void @delay_once(i64 1)
  br label %latch

right:                                            ; preds = %header
  call void @delay_once(i64 2)
  br label %latch

latch:                                            ; preds = %right, %left
  br label %header, !llvm.loop !606
}

define i64 @exact_read_consistency_retry(ptr %state) {
entry:
  %scratch = alloca i64, align 8
  br label %header

header:                                           ; preds = %latch, %entry
  %guard = load volatile i64, ptr %state, align 8
  call void @__ebpfos_koperation_a91ebb3a4a6283bb102dc9149110052335d5fb24cf2033a0995b949851c865bb()
  %snapshot = load volatile i64, ptr %state, align 8
  %stable = icmp eq i64 %snapshot, %guard
  br i1 %stable, label %done, label %latch

latch:                                            ; preds = %header
  store volatile i64 %snapshot, ptr %scratch, align 8
  %empty = icmp eq i64 %guard, 0
  br i1 %empty, label %empty.exit, label %header

done:                                             ; preds = %header
  ret i64 %snapshot

empty.exit:                                       ; preds = %latch
  ret i64 0
}

; Function Attrs: nocallback nofree nounwind willreturn memory(argmem: readwrite)
declare void @llvm.memcpy.p0.p0.i64(ptr noalias nocapture writeonly, ptr noalias nocapture readonly, i64, i1 immarg) #17

declare ptr @__ebpfos_bpf_rdonly_cast_return_consume_inode_30_backing_dev_info(ptr, i32) section ".ksyms"

declare ptr @__ebpfos_bpf_rdonly_cast_dentry(ptr, i32) section ".ksyms"

attributes #0 = { mustprogress nofree noinline norecurse nosync nounwind willreturn memory(readwrite, inaccessiblemem: none) "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #1 = { nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #2 = { nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #3 = { mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: read) "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #4 = { mustprogress nofree noinline norecurse nosync nounwind willreturn memory(read, inaccessiblemem: none) "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #5 = { noinline nounwind optnone "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #6 = { "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #7 = { noinline nounwind "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #8 = { nocallback nofree nounwind willreturn memory(argmem: write) }
attributes #9 = { nounwind "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #10 = { mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: write) "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #11 = { mustprogress nofree noinline norecurse nosync nounwind willreturn memory(argmem: readwrite) "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #12 = { mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: readwrite) "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" }
attributes #13 = { allocsize(0) }
attributes #14 = { allocsize(1) }
attributes #15 = { allocsize(0,1) }
attributes #16 = { noreturn }
attributes #17 = { nocallback nofree nounwind willreturn memory(argmem: readwrite) }
attributes #18 = { nounwind }

!llvm.dbg.cu = !{!2}
!llvm.module.flags = !{!80, !81, !82, !83, !84}
!llvm.ident = !{!85}

!0 = !DIGlobalVariableExpression(var: !1, expr: !DIExpression())
!1 = distinct !DIGlobalVariable(name: "__dentry_cache", scope: !2, file: !10, line: 50, type: !79, isLocal: false, isDefinition: true)
!2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !70, splitDebugInlining: false, nameTableKind: None)
!3 = !DIFile(filename: "/tmp/tmphazhui_s/origin.c", directory: "/workspaces/repository", checksumkind: CSK_MD5, checksum: "05b08aa7f28aa652c7b3532c4f21a0cd")
!4 = !{!5, !7, !8, !69}
!5 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !6, size: 64)
!6 = !DIBasicType(name: "unsigned char", size: 8, encoding: DW_ATE_unsigned_char)
!7 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)
!8 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !9, size: 64)
!9 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "dentry", file: !10, line: 41, size: 1344, elements: !11)
!10 = !DIFile(filename: "/tmp/tmphazhui_s/origin.c", directory: "", checksumkind: CSK_MD5, checksum: "05b08aa7f28aa652c7b3532c4f21a0cd")
!11 = !{!12, !13, !19, !20, !40, !44, !49}
!12 = !DIDerivedType(tag: DW_TAG_member, name: "flags", scope: !9, file: !10, line: 42, baseType: !7, size: 64)
!13 = !DIDerivedType(tag: DW_TAG_member, name: "pending", scope: !9, file: !10, line: 43, baseType: !14, size: 64, offset: 64)
!14 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !15, size: 64)
!15 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "list_head", file: !10, line: 3, size: 128, elements: !16)
!16 = !{!17, !18}
!17 = !DIDerivedType(tag: DW_TAG_member, name: "next", scope: !15, file: !10, line: 4, baseType: !14, size: 64)
!18 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !15, file: !10, line: 5, baseType: !7, size: 64, offset: 64)
!19 = !DIDerivedType(tag: DW_TAG_member, name: "parent", scope: !9, file: !10, line: 44, baseType: !8, size: 64, offset: 128)
!20 = !DIDerivedType(tag: DW_TAG_member, name: "owner", scope: !9, file: !10, line: 45, baseType: !21, size: 64, offset: 192)
!21 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !22, size: 64)
!22 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "super_block", file: !10, line: 23, size: 384, elements: !23)
!23 = !{!24, !29, !30}
!24 = !DIDerivedType(tag: DW_TAG_member, name: "padding", scope: !22, file: !10, line: 24, baseType: !25, size: 192)
!25 = !DICompositeType(tag: DW_TAG_array_type, baseType: !26, size: 192, elements: !27)
!26 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)
!27 = !{!28}
!28 = !DISubrange(count: 24)
!29 = !DIDerivedType(tag: DW_TAG_member, name: "lru", scope: !22, file: !10, line: 25, baseType: !15, size: 128, offset: 192)
!30 = !DIDerivedType(tag: DW_TAG_member, name: "operations", scope: !22, file: !10, line: 26, baseType: !31, size: 64, offset: 320)
!31 = !DIDerivedType(tag: DW_TAG_volatile_type, baseType: !32)
!32 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !33, size: 64)
!33 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "owner_operations", file: !10, line: 19, size: 448, elements: !34)
!34 = !{!35, !39}
!35 = !DIDerivedType(tag: DW_TAG_member, name: "padding", scope: !33, file: !10, line: 20, baseType: !36, size: 384)
!36 = !DICompositeType(tag: DW_TAG_array_type, baseType: !26, size: 384, elements: !37)
!37 = !{!38}
!38 = !DISubrange(count: 48)
!39 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !33, file: !10, line: 21, baseType: !7, size: 64, offset: 384)
!40 = !DIDerivedType(tag: DW_TAG_member, name: "padding", scope: !9, file: !10, line: 46, baseType: !41, size: 960, offset: 256)
!41 = !DICompositeType(tag: DW_TAG_array_type, baseType: !26, size: 960, elements: !42)
!42 = !{!43}
!43 = !DISubrange(count: 120)
!44 = !DIDerivedType(tag: DW_TAG_member, name: "sibling", scope: !9, file: !10, line: 47, baseType: !45, size: 64, offset: 1216)
!45 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "node", file: !10, line: 2, size: 64, elements: !46)
!46 = !{!47}
!47 = !DIDerivedType(tag: DW_TAG_member, name: "next", scope: !45, file: !10, line: 2, baseType: !48, size: 64)
!48 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !45, size: 64)
!49 = !DIDerivedType(tag: DW_TAG_member, name: "inode", scope: !9, file: !10, line: 48, baseType: !50, size: 64, offset: 1280)
!50 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !51, size: 64)
!51 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "inode", file: !10, line: 28, size: 2496, elements: !52)
!52 = !{!53, !57, !59, !68}
!53 = !DIDerivedType(tag: DW_TAG_member, name: "padding", scope: !51, file: !10, line: 29, baseType: !54, size: 2304)
!54 = !DICompositeType(tag: DW_TAG_array_type, baseType: !26, size: 2304, elements: !55)
!55 = !{!56}
!56 = !DISubrange(count: 288)
!57 = !DIDerivedType(tag: DW_TAG_member, name: "state", scope: !51, file: !10, line: 30, baseType: !58, size: 32, offset: 2304)
!58 = !DIBasicType(name: "unsigned int", size: 32, encoding: DW_ATE_unsigned)
!59 = !DIDerivedType(tag: DW_TAG_member, name: "backing", scope: !51, file: !10, line: 31, baseType: !60, size: 64, offset: 2368)
!60 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !61, size: 64)
!61 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "backing_dev_info", file: !10, line: 34, size: 1568, elements: !62)
!62 = !{!63, !67}
!63 = !DIDerivedType(tag: DW_TAG_member, name: "padding", scope: !61, file: !10, line: 35, baseType: !64, size: 1536)
!64 = !DICompositeType(tag: DW_TAG_array_type, baseType: !26, size: 1536, elements: !65)
!65 = !{!66}
!66 = !DISubrange(count: 192)
!67 = !DIDerivedType(tag: DW_TAG_member, name: "capabilities", scope: !61, file: !10, line: 36, baseType: !58, size: 32, offset: 1536)
!68 = !DIDerivedType(tag: DW_TAG_member, name: "owner", scope: !51, file: !10, line: 32, baseType: !21, size: 64, offset: 2432)
!69 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !26, size: 64)
!70 = !{!0, !71}
!71 = !DIGlobalVariableExpression(var: !72, expr: !DIExpression())
!72 = distinct !DIGlobalVariable(name: "wait_table", scope: !2, file: !10, line: 51, type: !73, isLocal: false, isDefinition: true)
!73 = !DICompositeType(tag: DW_TAG_array_type, baseType: !74, size: 16384, elements: !77)
!74 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "wait_bucket", file: !10, line: 38, size: 64, elements: !75)
!75 = !{!76}
!76 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !74, file: !10, line: 39, baseType: !7, size: 64)
!77 = !{!78}
!78 = !DISubrange(count: 256)
!79 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!80 = !{i32 7, !"Dwarf Version", i32 5}
!81 = !{i32 2, !"Debug Info Version", i32 3}
!82 = !{i32 1, !"wchar_size", i32 4}
!83 = !{i32 7, !"frame-pointer", i32 2}
!84 = !{i32 7, !"debug-info-assignment-tracking", i1 true}
!85 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!86 = distinct !DISubprogram(name: "reject_mutable_backing", scope: !10, file: !10, line: 107, type: !87, scopeLine: 107, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !89)
!87 = !DISubroutineType(types: !88)
!88 = !{null, !50}
!89 = !{!90, !91}
!90 = !DILocalVariable(name: "inode", arg: 1, scope: !86, file: !10, line: 107, type: !50)
!91 = !DILocalVariable(name: "backing", scope: !86, file: !10, line: 108, type: !60)
!92 = !DILocation(line: 0, scope: !86)
!93 = !DILocation(line: 108, column: 46, scope: !86)
!94 = !DILocation(line: 109, column: 15, scope: !95)
!95 = distinct !DILexicalBlock(scope: !86, file: !10, line: 109, column: 15)
!96 = !DILocation(line: 109, column: 15, scope: !86)
!97 = !DILocation(line: 110, column: 22, scope: !95)
!98 = !DILocation(line: 110, column: 35, scope: !95)
!99 = !{!100, !103, i64 192}
!100 = !{!"backing_dev_info", !101, i64 0, !103, i64 192}
!101 = !{!"omnipotent char", !102, i64 0}
!102 = !{!"Simple C/C++ TBAA"}
!103 = !{!"int", !101, i64 0}
!104 = !DILocation(line: 110, column: 13, scope: !95)
!105 = !DILocation(line: 111, column: 9, scope: !86)
!106 = distinct !DISubprogram(name: "inode_backing", scope: !10, file: !10, line: 77, type: !107, scopeLine: 77, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !109)
!107 = !DISubroutineType(types: !108)
!108 = !{!60, !50}
!109 = !{!110}
!110 = !DILocalVariable(name: "inode", arg: 1, scope: !106, file: !10, line: 77, type: !50)
!111 = !DILocation(line: 0, scope: !106)
!112 = !DILocation(line: 78, column: 16, scope: !113)
!113 = distinct !DILexicalBlock(scope: !106, file: !10, line: 78, column: 15)
!114 = !DILocation(line: 78, column: 15, scope: !106)
!115 = !DILocation(line: 80, column: 25, scope: !106)
!116 = !{!117, !118, i64 296}
!117 = !{!"inode", !101, i64 0, !103, i64 288, !118, i64 296, !118, i64 304}
!118 = !{!"any pointer", !101, i64 0}
!119 = !DILocation(line: 80, column: 11, scope: !106)
!120 = !DILocation(line: 81, column: 9, scope: !106)
!121 = distinct !DISubprogram(name: "reject_stack_pointer_identity", scope: !10, file: !10, line: 113, type: !122, scopeLine: 113, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !124)
!122 = !DISubroutineType(types: !123)
!123 = !{!7}
!124 = !{!125}
!125 = !DILocalVariable(name: "local", scope: !121, file: !10, line: 114, type: !7)
!126 = distinct !DIAssignID()
!127 = !DILocation(line: 0, scope: !121)
!128 = !DILocation(line: 114, column: 11, scope: !121)
!129 = !DILocation(line: 114, column: 25, scope: !121)
!130 = !{!131, !131, i64 0}
!131 = !{!"long", !101, i64 0}
!132 = distinct !DIAssignID()
!133 = !DILocalVariable(name: "pointer", arg: 1, scope: !134, file: !10, line: 83, type: !79)
!134 = distinct !DISubprogram(name: "pointer_bucket", scope: !10, file: !10, line: 83, type: !135, scopeLine: 83, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !138)
!135 = !DISubroutineType(types: !136)
!136 = !{!137, !79}
!137 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !74, size: 64)
!138 = !{!133, !139}
!139 = !DILocalVariable(name: "identity", scope: !134, file: !10, line: 84, type: !7)
!140 = !DILocation(line: 0, scope: !134, inlinedAt: !141)
!141 = distinct !DILocation(line: 115, column: 18, scope: !121)
!142 = !DILocation(line: 84, column: 36, scope: !134, inlinedAt: !141)
!143 = !DILocation(line: 85, column: 40, scope: !134, inlinedAt: !141)
!144 = !DILocation(line: 85, column: 65, scope: !134, inlinedAt: !141)
!145 = !DILocation(line: 85, column: 19, scope: !134, inlinedAt: !141)
!146 = !DILocation(line: 115, column: 42, scope: !121)
!147 = !{!148, !131, i64 0}
!148 = !{!"wait_bucket", !131, i64 0}
!149 = !DILocation(line: 116, column: 9, scope: !121)
!150 = !DILocation(line: 115, column: 11, scope: !121)
!151 = distinct !DISubprogram(name: "exact_stack_fill", scope: !10, file: !10, line: 118, type: !122, scopeLine: 118, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !152)
!152 = !{!153}
!153 = !DILocalVariable(name: "local", scope: !151, file: !10, line: 119, type: !154)
!154 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "local_fill", file: !10, line: 15, size: 448, elements: !155)
!155 = !{!156, !160}
!156 = !DIDerivedType(tag: DW_TAG_member, name: "prefix", scope: !154, file: !10, line: 16, baseType: !157, size: 256)
!157 = !DICompositeType(tag: DW_TAG_array_type, baseType: !7, size: 256, elements: !158)
!158 = !{!159}
!159 = !DISubrange(count: 4)
!160 = !DIDerivedType(tag: DW_TAG_member, name: "slice", scope: !154, file: !10, line: 17, baseType: !161, size: 192, offset: 256)
!161 = !DICompositeType(tag: DW_TAG_array_type, baseType: !7, size: 192, elements: !162)
!162 = !{!163}
!163 = !DISubrange(count: 3)
!164 = !DILocation(line: 119, column: 11, scope: !151)
!165 = !DILocation(line: 119, column: 29, scope: !151)
!166 = !DILocation(line: 121, column: 22, scope: !151)
!167 = !DILocation(line: 120, column: 11, scope: !151)
!168 = !DILocation(line: 122, column: 24, scope: !151)
!169 = !DILocation(line: 122, column: 18, scope: !151)
!170 = !DILocation(line: 123, column: 9, scope: !151)
!171 = !DILocation(line: 122, column: 11, scope: !151)
!172 = !DISubprogram(name: "__ebpfos_component_llvm_memset_p0_i64", scope: !10, file: !10, line: 53, type: !173, flags: DIFlagPrototyped, spFlags: DISPFlagOptimized, retainedNodes: !176)
!173 = !DISubroutineType(types: !174)
!174 = !{null, !79, !6, !7, !175}
!175 = !DIBasicType(name: "_Bool", size: 8, encoding: DW_ATE_boolean)
!176 = !{!177, !178, !179, !180}
!177 = !DILocalVariable(arg: 1, scope: !172, file: !10, line: 53, type: !79)
!178 = !DILocalVariable(arg: 2, scope: !172, file: !10, line: 53, type: !6)
!179 = !DILocalVariable(arg: 3, scope: !172, file: !10, line: 53, type: !7)
!180 = !DILocalVariable(arg: 4, scope: !172, file: !10, line: 53, type: !175)
!181 = distinct !DISubprogram(name: "exact_nonzero_stack_fill", scope: !10, file: !10, line: 125, type: !122, scopeLine: 125, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !182)
!182 = !{!183}
!183 = !DILocalVariable(name: "local", scope: !181, file: !10, line: 126, type: !154)
!184 = !DILocation(line: 126, column: 11, scope: !181)
!185 = !DILocation(line: 126, column: 29, scope: !181)
!186 = !DILocation(line: 128, column: 22, scope: !181)
!187 = !DILocation(line: 127, column: 11, scope: !181)
!188 = !DILocation(line: 129, column: 24, scope: !181)
!189 = !DILocation(line: 129, column: 18, scope: !181)
!190 = !DILocation(line: 130, column: 9, scope: !181)
!191 = !DILocation(line: 129, column: 11, scope: !181)
!192 = distinct !DISubprogram(name: "reject_dynamic_stack_fill", scope: !10, file: !10, line: 132, type: !193, scopeLine: 132, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !195)
!193 = !DISubroutineType(types: !194)
!194 = !{null, !7}
!195 = !{!196, !197}
!196 = !DILocalVariable(name: "length", arg: 1, scope: !192, file: !10, line: 132, type: !7)
!197 = !DILocalVariable(name: "local", scope: !192, file: !10, line: 133, type: !154)
!198 = !DILocation(line: 132, column: 54, scope: !192)
!199 = !DILocation(line: 133, column: 11, scope: !192)
!200 = !DILocation(line: 133, column: 29, scope: !192)
!201 = !DILocation(line: 135, column: 22, scope: !192)
!202 = !DILocation(line: 135, column: 32, scope: !192)
!203 = !DILocation(line: 134, column: 11, scope: !192)
!204 = !DILocation(line: 136, column: 9, scope: !192)
!205 = distinct !DISubprogram(name: "reject_ambiguous_stack_fill", scope: !10, file: !10, line: 138, type: !206, scopeLine: 138, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !208)
!206 = !DISubroutineType(types: !207)
!207 = !{null, !175}
!208 = !{!209, !210, !211, !212}
!209 = !DILocalVariable(name: "select_right", arg: 1, scope: !205, file: !10, line: 138, type: !175)
!210 = !DILocalVariable(name: "left", scope: !205, file: !10, line: 139, type: !154)
!211 = !DILocalVariable(name: "right", scope: !205, file: !10, line: 140, type: !154)
!212 = !DILocalVariable(name: "slice", scope: !205, file: !10, line: 141, type: !79)
!213 = !{!214, !214, i64 0}
!214 = !{!"_Bool", !101, i64 0}
!215 = !DILocation(line: 138, column: 48, scope: !205)
!216 = !DILocation(line: 139, column: 11, scope: !205)
!217 = !DILocation(line: 139, column: 29, scope: !205)
!218 = !DILocation(line: 140, column: 11, scope: !205)
!219 = !DILocation(line: 140, column: 29, scope: !205)
!220 = !DILocation(line: 141, column: 11, scope: !205)
!221 = !DILocation(line: 141, column: 17, scope: !205)
!222 = !DILocation(line: 141, column: 25, scope: !205)
!223 = !{i8 0, i8 2}
!224 = !{}
!225 = !DILocation(line: 141, column: 47, scope: !205)
!226 = !DILocation(line: 141, column: 61, scope: !205)
!227 = !{!118, !118, i64 0}
!228 = !DILocation(line: 143, column: 15, scope: !205)
!229 = !DILocation(line: 142, column: 11, scope: !205)
!230 = !DILocation(line: 144, column: 9, scope: !205)
!231 = distinct !DISubprogram(name: "reject_out_of_bounds_stack_fill", scope: !10, file: !10, line: 146, type: !232, scopeLine: 146, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !234)
!232 = !DISubroutineType(types: !233)
!233 = !{null}
!234 = !{!235}
!235 = !DILocalVariable(name: "local", scope: !231, file: !10, line: 147, type: !154)
!236 = !DILocation(line: 147, column: 11, scope: !231)
!237 = !DILocation(line: 147, column: 29, scope: !231)
!238 = !DILocation(line: 149, column: 39, scope: !231)
!239 = !DILocation(line: 148, column: 11, scope: !231)
!240 = !DILocation(line: 150, column: 9, scope: !231)
!241 = distinct !DISubprogram(name: "reject_volatile_stack_fill", scope: !10, file: !10, line: 152, type: !232, scopeLine: 152, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !242)
!242 = !{!243}
!243 = !DILocalVariable(name: "local", scope: !241, file: !10, line: 153, type: !154)
!244 = !DILocation(line: 153, column: 11, scope: !241)
!245 = !DILocation(line: 153, column: 29, scope: !241)
!246 = !DILocation(line: 155, column: 22, scope: !241)
!247 = !DILocation(line: 154, column: 11, scope: !241)
!248 = !DILocation(line: 156, column: 9, scope: !241)
!249 = distinct !DISubprogram(name: "reject_misaligned_stack_fill", scope: !10, file: !10, line: 158, type: !232, scopeLine: 158, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !250)
!250 = !{!251}
!251 = !DILocalVariable(name: "local", scope: !249, file: !10, line: 159, type: !154)
!252 = !DILocation(line: 159, column: 11, scope: !249)
!253 = !DILocation(line: 159, column: 29, scope: !249)
!254 = !DILocation(line: 161, column: 39, scope: !249)
!255 = !DILocation(line: 160, column: 11, scope: !249)
!256 = !DILocation(line: 162, column: 9, scope: !249)
!257 = distinct !DISubprogram(name: "reject_non_multiple_stack_fill", scope: !10, file: !10, line: 164, type: !232, scopeLine: 164, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !258)
!258 = !{!259}
!259 = !DILocalVariable(name: "local", scope: !257, file: !10, line: 165, type: !154)
!260 = !DILocation(line: 165, column: 11, scope: !257)
!261 = !DILocation(line: 165, column: 29, scope: !257)
!262 = !DILocation(line: 167, column: 22, scope: !257)
!263 = !DILocation(line: 166, column: 11, scope: !257)
!264 = !DILocation(line: 168, column: 9, scope: !257)
!265 = distinct !DISubprogram(name: "publish_waiter", scope: !10, file: !10, line: 208, type: !266, scopeLine: 208, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !268)
!266 = !DISubroutineType(types: !267)
!267 = !{!8, !8}
!268 = !{!269, !270}
!269 = !DILocalVariable(name: "slot", arg: 1, scope: !265, file: !10, line: 208, type: !8)
!270 = !DILocalVariable(name: "waiter", scope: !265, file: !10, line: 209, type: !15)
!271 = distinct !DIAssignID()
!272 = !DILocation(line: 0, scope: !265)
!273 = !DILocation(line: 209, column: 11, scope: !265)
!274 = !DILocation(line: 209, column: 28, scope: !265)
!275 = distinct !DIAssignID()
!276 = !DILocation(line: 210, column: 17, scope: !265)
!277 = !DILocation(line: 210, column: 25, scope: !265)
!278 = !{!279, !118, i64 8}
!279 = !{!"dentry", !131, i64 0, !118, i64 8, !118, i64 16, !118, i64 24, !101, i64 32, !280, i64 152, !118, i64 160}
!280 = !{!"node", !118, i64 0}
!281 = !DILocation(line: 211, column: 18, scope: !265)
!282 = !DILocation(line: 212, column: 9, scope: !265)
!283 = !DILocation(line: 211, column: 11, scope: !265)
!284 = distinct !DISubprogram(name: "target", scope: !10, file: !10, line: 176, type: !266, scopeLine: 176, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !285)
!285 = !{!286, !287, !297, !298, !299, !300, !301, !303, !305}
!286 = !DILocalVariable(name: "slot", arg: 1, scope: !284, file: !10, line: 176, type: !8)
!287 = !DILocalVariable(name: "wait", scope: !284, file: !10, line: 177, type: !288)
!288 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "local_wait", file: !10, line: 11, size: 192, elements: !289)
!289 = !{!290, !291}
!290 = !DIDerivedType(tag: DW_TAG_member, name: "key", scope: !288, file: !10, line: 12, baseType: !79, size: 64)
!291 = !DIDerivedType(tag: DW_TAG_member, name: "entry", scope: !288, file: !10, line: 13, baseType: !292, size: 128, offset: 64)
!292 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "local_link", file: !10, line: 7, size: 128, elements: !293)
!293 = !{!294, !296}
!294 = !DIDerivedType(tag: DW_TAG_member, name: "next", scope: !292, file: !10, line: 8, baseType: !295, size: 64)
!295 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !292, size: 64)
!296 = !DIDerivedType(tag: DW_TAG_member, name: "prev", scope: !292, file: !10, line: 9, baseType: !295, size: 64, offset: 64)
!297 = !DILocalVariable(name: "parent", scope: !284, file: !10, line: 181, type: !8)
!298 = !DILocalVariable(name: "current", scope: !284, file: !10, line: 185, type: !48)
!299 = !DILocalVariable(name: "value", scope: !284, file: !10, line: 186, type: !7)
!300 = !DILocalVariable(name: "pending", scope: !284, file: !10, line: 187, type: !14)
!301 = !DILocalVariable(name: "next", scope: !302, file: !10, line: 189, type: !14)
!302 = distinct !DILexicalBlock(scope: !284, file: !10, line: 188, column: 27)
!303 = !DILocalVariable(name: "object", scope: !304, file: !10, line: 195, type: !8)
!304 = distinct !DILexicalBlock(scope: !284, file: !10, line: 194, column: 27)
!305 = !DILocalVariable(name: "next", scope: !304, file: !10, line: 198, type: !48)
!306 = distinct !DIAssignID()
!307 = !DILocation(line: 0, scope: !284)
!308 = !DILocation(line: 177, column: 11, scope: !284)
!309 = !DILocalVariable(name: "wait", arg: 1, scope: !310, file: !10, line: 60, type: !313)
!310 = distinct !DISubprogram(name: "init_local_wait", scope: !10, file: !10, line: 60, type: !311, scopeLine: 60, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !314)
!311 = !DISubroutineType(types: !312)
!312 = !{null, !313, !79}
!313 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !288, size: 64)
!314 = !{!309, !315}
!315 = !DILocalVariable(name: "key", arg: 2, scope: !310, file: !10, line: 60, type: !79)
!316 = !DILocation(line: 0, scope: !310, inlinedAt: !317)
!317 = distinct !DILocation(line: 178, column: 11, scope: !284)
!318 = !DILocation(line: 61, column: 21, scope: !310, inlinedAt: !317)
!319 = !{!320, !118, i64 0}
!320 = !{!"local_wait", !118, i64 0, !321, i64 8}
!321 = !{!"local_link", !118, i64 0, !118, i64 8}
!322 = distinct !DIAssignID()
!323 = !DILocation(line: 62, column: 37, scope: !310, inlinedAt: !317)
!324 = !DILocation(line: 62, column: 28, scope: !310, inlinedAt: !317)
!325 = !{!320, !118, i64 8}
!326 = distinct !DIAssignID()
!327 = !DILocation(line: 63, column: 23, scope: !310, inlinedAt: !317)
!328 = !DILocation(line: 63, column: 28, scope: !310, inlinedAt: !317)
!329 = !{!320, !118, i64 16}
!330 = distinct !DIAssignID()
!331 = !DILocation(line: 179, column: 20, scope: !332)
!332 = distinct !DILexicalBlock(scope: !284, file: !10, line: 179, column: 15)
!333 = !DILocation(line: 179, column: 26, scope: !332)
!334 = !DILocation(line: 179, column: 31, scope: !332)
!335 = !DILocation(line: 179, column: 15, scope: !284)
!336 = !DILocation(line: 180, column: 25, scope: !332)
!337 = !{!279, !131, i64 0}
!338 = !DILocation(line: 180, column: 13, scope: !332)
!339 = !DILocation(line: 181, column: 41, scope: !284)
!340 = !{!279, !118, i64 16}
!341 = !DILocation(line: 182, column: 11, scope: !284)
!342 = !DILocation(line: 183, column: 21, scope: !343)
!343 = distinct !DILexicalBlock(scope: !284, file: !10, line: 183, column: 15)
!344 = !DILocation(line: 183, column: 27, scope: !343)
!345 = !DILocation(line: 183, column: 15, scope: !284)
!346 = !DILocation(line: 184, column: 32, scope: !343)
!347 = !{!279, !118, i64 24}
!348 = !DILocation(line: 185, column: 40, scope: !284)
!349 = !DILocation(line: 185, column: 48, scope: !284)
!350 = !{!279, !118, i64 152}
!351 = !DILocation(line: 187, column: 45, scope: !284)
!352 = !DILocation(line: 188, column: 11, scope: !284)
!353 = !DILocation(line: 194, column: 11, scope: !284)
!354 = !DILocation(line: 189, column: 47, scope: !302)
!355 = !{!356, !118, i64 0}
!356 = !{!"list_head", !118, i64 0, !131, i64 8}
!357 = !DILocation(line: 0, scope: !302)
!358 = !DILocation(line: 190, column: 31, scope: !302)
!359 = !{!356, !131, i64 8}
!360 = !DILocation(line: 190, column: 19, scope: !302)
!361 = !DILocation(line: 191, column: 28, scope: !302)
!362 = distinct !{!362, !352, !363, !364, !365}
!363 = !DILocation(line: 193, column: 11, scope: !284)
!364 = !{!"llvm.loop.mustprogress"}
!365 = !{!"llvm.loop.unroll.disable"}
!366 = !DILocation(line: 0, scope: !304)
!367 = !DILocation(line: 197, column: 29, scope: !304)
!368 = !DILocation(line: 198, column: 42, scope: !304)
!369 = !{!280, !118, i64 0}
!370 = !DILocation(line: 199, column: 32, scope: !304)
!371 = distinct !{!371, !353, !372, !364, !365}
!372 = !DILocation(line: 201, column: 11, scope: !284)
!373 = !DILocation(line: 202, column: 15, scope: !284)
!374 = !DILocation(line: 204, column: 25, scope: !284)
!375 = !DILocation(line: 205, column: 18, scope: !284)
!376 = !DILocation(line: 205, column: 11, scope: !284)
!377 = !DILocation(line: 206, column: 9, scope: !284)
!378 = !DILocation(line: 184, column: 39, scope: !343)
!379 = !DILocation(line: 184, column: 13, scope: !343)
!380 = distinct !DISubprogram(name: "finish_progress", scope: !10, file: !10, line: 220, type: !266, scopeLine: 220, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !381)
!381 = !{!382}
!382 = !DILocalVariable(name: "slot", arg: 1, scope: !380, file: !10, line: 220, type: !8)
!383 = distinct !DIAssignID()
!384 = !DILocation(line: 221, column: 11, scope: !380)
!385 = !DILocation(line: 0, scope: !380)
!386 = !DILocalVariable(name: "slot", arg: 1, scope: !387, file: !10, line: 215, type: !8)
!387 = distinct !DISubprogram(name: "lock_for_progress", scope: !10, file: !10, line: 215, type: !388, scopeLine: 215, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !390)
!388 = !DISubroutineType(types: !389)
!389 = !{!175, !8}
!390 = !{!386}
!391 = !DILocation(line: 0, scope: !387, inlinedAt: !392)
!392 = distinct !DILocation(line: 221, column: 18, scope: !380)
!393 = !DILocation(line: 216, column: 24, scope: !387, inlinedAt: !392)
!394 = !DILocation(line: 216, column: 30, scope: !387, inlinedAt: !392)
!395 = !DILocation(line: 0, scope: !284, inlinedAt: !396)
!396 = distinct !DILocation(line: 222, column: 20, scope: !397)
!397 = distinct !DILexicalBlock(scope: !380, file: !10, line: 221, column: 43)
!398 = !DILocation(line: 177, column: 11, scope: !284, inlinedAt: !396)
!399 = !DILocation(line: 0, scope: !310, inlinedAt: !400)
!400 = distinct !DILocation(line: 178, column: 11, scope: !284, inlinedAt: !396)
!401 = !DILocation(line: 61, column: 21, scope: !310, inlinedAt: !400)
!402 = !DILocation(line: 62, column: 37, scope: !310, inlinedAt: !400)
!403 = !DILocation(line: 62, column: 28, scope: !310, inlinedAt: !400)
!404 = !DILocation(line: 63, column: 23, scope: !310, inlinedAt: !400)
!405 = !DILocation(line: 63, column: 28, scope: !310, inlinedAt: !400)
!406 = !DILocation(line: 179, column: 20, scope: !332, inlinedAt: !396)
!407 = !DILocation(line: 179, column: 26, scope: !332, inlinedAt: !396)
!408 = !DILocation(line: 179, column: 31, scope: !332, inlinedAt: !396)
!409 = !DILocation(line: 179, column: 15, scope: !284, inlinedAt: !396)
!410 = !DILocation(line: 180, column: 25, scope: !332, inlinedAt: !396)
!411 = !DILocation(line: 180, column: 13, scope: !332, inlinedAt: !396)
!412 = !DILocation(line: 181, column: 41, scope: !284, inlinedAt: !396)
!413 = !DILocation(line: 182, column: 11, scope: !284, inlinedAt: !396)
!414 = !DILocation(line: 183, column: 21, scope: !343, inlinedAt: !396)
!415 = !DILocation(line: 183, column: 27, scope: !343, inlinedAt: !396)
!416 = !DILocation(line: 183, column: 15, scope: !284, inlinedAt: !396)
!417 = !DILocation(line: 184, column: 32, scope: !343, inlinedAt: !396)
!418 = !DILocation(line: 185, column: 40, scope: !284, inlinedAt: !396)
!419 = !DILocation(line: 185, column: 48, scope: !284, inlinedAt: !396)
!420 = !DILocation(line: 187, column: 45, scope: !284, inlinedAt: !396)
!421 = !DILocation(line: 188, column: 11, scope: !284, inlinedAt: !396)
!422 = !DILocation(line: 194, column: 11, scope: !284, inlinedAt: !396)
!423 = !DILocation(line: 189, column: 47, scope: !302, inlinedAt: !396)
!424 = !DILocation(line: 0, scope: !302, inlinedAt: !396)
!425 = !DILocation(line: 190, column: 31, scope: !302, inlinedAt: !396)
!426 = !DILocation(line: 190, column: 19, scope: !302, inlinedAt: !396)
!427 = !DILocation(line: 191, column: 28, scope: !302, inlinedAt: !396)
!428 = distinct !{!428, !421, !429, !364, !365}
!429 = !DILocation(line: 193, column: 11, scope: !284, inlinedAt: !396)
!430 = !DILocation(line: 0, scope: !304, inlinedAt: !396)
!431 = !DILocation(line: 197, column: 29, scope: !304, inlinedAt: !396)
!432 = !DILocation(line: 198, column: 42, scope: !304, inlinedAt: !396)
!433 = !DILocation(line: 199, column: 32, scope: !304, inlinedAt: !396)
!434 = distinct !{!434, !422, !435, !364, !365}
!435 = !DILocation(line: 201, column: 11, scope: !284, inlinedAt: !396)
!436 = !DILocation(line: 202, column: 15, scope: !284, inlinedAt: !396)
!437 = !DILocation(line: 204, column: 25, scope: !284, inlinedAt: !396)
!438 = !DILocation(line: 205, column: 18, scope: !284, inlinedAt: !396)
!439 = !DILocation(line: 205, column: 11, scope: !284, inlinedAt: !396)
!440 = !DILocation(line: 184, column: 39, scope: !343, inlinedAt: !396)
!441 = !DILocation(line: 184, column: 13, scope: !343, inlinedAt: !396)
!442 = !DILocation(line: 206, column: 9, scope: !284, inlinedAt: !396)
!443 = !DILocation(line: 223, column: 18, scope: !444)
!444 = distinct !DILexicalBlock(scope: !397, file: !10, line: 223, column: 17)
!445 = !DILocation(line: 223, column: 17, scope: !397)
!446 = distinct !{!446, !384, !447, !364, !365}
!447 = !DILocation(line: 225, column: 11, scope: !380)
!448 = !DILocation(line: 227, column: 9, scope: !380)
!449 = !DILocation(line: 0, scope: !310)
!450 = !DILocation(line: 61, column: 21, scope: !310)
!451 = !DILocation(line: 62, column: 37, scope: !310)
!452 = !DILocation(line: 62, column: 28, scope: !310)
!453 = !DILocation(line: 63, column: 23, scope: !310)
!454 = !DILocation(line: 63, column: 28, scope: !310)
!455 = !DILocation(line: 64, column: 9, scope: !310)
!456 = distinct !DISubprogram(name: "drop_inode", scope: !10, file: !10, line: 170, type: !457, scopeLine: 170, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !459)
!457 = !DISubroutineType(types: !458)
!458 = !{null, !8}
!459 = !{!460, !461}
!460 = !DILocalVariable(name: "slot", arg: 1, scope: !456, file: !10, line: 170, type: !8)
!461 = !DILocalVariable(name: "inode", scope: !456, file: !10, line: 171, type: !50)
!462 = !DILocation(line: 0, scope: !456)
!463 = !DILocation(line: 171, column: 39, scope: !456)
!464 = !{!279, !118, i64 160}
!465 = !DILocation(line: 172, column: 18, scope: !456)
!466 = !DILocation(line: 172, column: 24, scope: !456)
!467 = !{!117, !103, i64 288}
!468 = !DILocalVariable(name: "inode", arg: 1, scope: !469, file: !10, line: 88, type: !50)
!469 = distinct !DISubprogram(name: "consume_inode", scope: !10, file: !10, line: 88, type: !87, scopeLine: 88, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !470)
!470 = !{!468, !471, !472, !473}
!471 = !DILocalVariable(name: "owner", scope: !469, file: !10, line: 93, type: !21)
!472 = !DILocalVariable(name: "operations", scope: !469, file: !10, line: 94, type: !32)
!473 = !DILocalVariable(name: "backing", scope: !469, file: !10, line: 99, type: !60)
!474 = !DILocation(line: 0, scope: !469, inlinedAt: !475)
!475 = distinct !DILocation(line: 173, column: 11, scope: !456)
!476 = !DILocation(line: 89, column: 16, scope: !477, inlinedAt: !475)
!477 = distinct !DILexicalBlock(scope: !469, file: !10, line: 89, column: 15)
!478 = !DILocation(line: 89, column: 15, scope: !469, inlinedAt: !475)
!479 = !DILocation(line: 90, column: 13, scope: !480, inlinedAt: !475)
!480 = distinct !DILexicalBlock(scope: !477, file: !10, line: 89, column: 23)
!481 = !DILocation(line: 91, column: 13, scope: !480, inlinedAt: !475)
!482 = !DILocation(line: 93, column: 46, scope: !469, inlinedAt: !475)
!483 = !{!117, !118, i64 304}
!484 = !DILocation(line: 96, column: 33, scope: !485, inlinedAt: !475)
!485 = distinct !DILexicalBlock(scope: !469, file: !10, line: 95, column: 15)
!486 = !DILocation(line: 96, column: 13, scope: !485, inlinedAt: !475)
!487 = !DILocation(line: 97, column: 39, scope: !469, inlinedAt: !475)
!488 = !{!489, !131, i64 48}
!489 = !{!"owner_operations", !101, i64 0, !131, i64 48}
!490 = !DILocation(line: 97, column: 24, scope: !469, inlinedAt: !475)
!491 = !DILocation(line: 98, column: 27, scope: !469, inlinedAt: !475)
!492 = !DILocation(line: 0, scope: !134, inlinedAt: !493)
!493 = distinct !DILocation(line: 98, column: 27, scope: !469, inlinedAt: !475)
!494 = !DILocation(line: 85, column: 40, scope: !134, inlinedAt: !493)
!495 = !DILocation(line: 85, column: 65, scope: !134, inlinedAt: !493)
!496 = !DILocation(line: 85, column: 19, scope: !134, inlinedAt: !493)
!497 = !DILocation(line: 98, column: 58, scope: !469, inlinedAt: !475)
!498 = !DILocation(line: 98, column: 24, scope: !469, inlinedAt: !475)
!499 = !DILocation(line: 0, scope: !106, inlinedAt: !500)
!500 = distinct !DILocation(line: 99, column: 46, scope: !469, inlinedAt: !475)
!501 = !DILocation(line: 78, column: 16, scope: !113, inlinedAt: !500)
!502 = !DILocation(line: 78, column: 15, scope: !106, inlinedAt: !500)
!503 = !DILocation(line: 80, column: 25, scope: !106, inlinedAt: !500)
!504 = !DILocation(line: 80, column: 11, scope: !106, inlinedAt: !500)
!505 = !DILocation(line: 100, column: 15, scope: !506, inlinedAt: !475)
!506 = distinct !DILexicalBlock(scope: !469, file: !10, line: 100, column: 15)
!507 = !DILocation(line: 100, column: 15, scope: !469, inlinedAt: !475)
!508 = !DILocation(line: 101, column: 38, scope: !506, inlinedAt: !475)
!509 = !DILocation(line: 101, column: 26, scope: !506, inlinedAt: !475)
!510 = !DILocation(line: 101, column: 13, scope: !506, inlinedAt: !475)
!511 = !DILocation(line: 102, column: 24, scope: !469, inlinedAt: !475)
!512 = !DILocation(line: 103, column: 11, scope: !469, inlinedAt: !475)
!513 = !DILocation(line: 103, column: 18, scope: !469, inlinedAt: !475)
!514 = !DILocalVariable(name: "inode", arg: 1, scope: !515, file: !10, line: 70, type: !50)
!515 = distinct !DISubprogram(name: "settle_inode", scope: !10, file: !10, line: 70, type: !516, scopeLine: 70, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !518)
!516 = !DISubroutineType(types: !517)
!517 = !{!175, !50}
!518 = !{!514}
!519 = !DILocation(line: 0, scope: !515, inlinedAt: !520)
!520 = distinct !DILocation(line: 103, column: 18, scope: !469, inlinedAt: !475)
!521 = !DILocation(line: 71, column: 24, scope: !522, inlinedAt: !520)
!522 = distinct !DILexicalBlock(scope: !515, file: !10, line: 71, column: 15)
!523 = !DILocation(line: 71, column: 30, scope: !522, inlinedAt: !520)
!524 = !DILocation(line: 71, column: 15, scope: !515, inlinedAt: !520)
!525 = !DILocalVariable(name: "inode", arg: 1, scope: !526, file: !10, line: 66, type: !50)
!526 = distinct !DISubprogram(name: "mark_inode_state", scope: !10, file: !10, line: 66, type: !87, scopeLine: 66, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !527)
!527 = !{!525}
!528 = !DILocation(line: 0, scope: !526, inlinedAt: !529)
!529 = distinct !DILocation(line: 73, column: 11, scope: !515, inlinedAt: !520)
!530 = !DILocation(line: 67, column: 18, scope: !526, inlinedAt: !529)
!531 = !DILocation(line: 67, column: 24, scope: !526, inlinedAt: !529)
!532 = !DILocation(line: 74, column: 11, scope: !515, inlinedAt: !520)
!533 = distinct !{!533, !512, !534, !364, !365}
!534 = !DILocation(line: 104, column: 11, scope: !469, inlinedAt: !475)
!535 = !DILocation(line: 94, column: 56, scope: !469, inlinedAt: !475)
!536 = !{!537, !118, i64 40}
!537 = !{!"super_block", !101, i64 0, !356, i64 24, !118, i64 40}
!538 = !DILocation(line: 95, column: 22, scope: !485, inlinedAt: !475)
!539 = !DILocation(line: 95, column: 28, scope: !485, inlinedAt: !475)
!540 = !DILocation(line: 95, column: 15, scope: !469, inlinedAt: !475)
!541 = !DILocation(line: 174, column: 9, scope: !456)
!542 = distinct !DISubprogram(name: "touch_owner", scope: !10, file: !10, line: 56, type: !543, scopeLine: 56, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !545)
!543 = !DISubroutineType(types: !544)
!544 = !{null, !14}
!545 = !{!546}
!546 = !DILocalVariable(name: "lru", arg: 1, scope: !542, file: !10, line: 56, type: !14)
!547 = !DILocation(line: 0, scope: !542)
!548 = !DILocation(line: 57, column: 16, scope: !542)
!549 = !DILocation(line: 57, column: 22, scope: !542)
!550 = !DILocation(line: 58, column: 9, scope: !542)
!551 = !DILocation(line: 0, scope: !469)
!552 = !DILocation(line: 89, column: 16, scope: !477)
!553 = !DILocation(line: 89, column: 15, scope: !469)
!554 = !DILocation(line: 90, column: 13, scope: !480)
!555 = !DILocation(line: 91, column: 13, scope: !480)
!556 = !DILocation(line: 93, column: 46, scope: !469)
!557 = !DILocation(line: 96, column: 33, scope: !485)
!558 = !DILocation(line: 96, column: 13, scope: !485)
!559 = !DILocation(line: 97, column: 39, scope: !469)
!560 = !DILocation(line: 97, column: 24, scope: !469)
!561 = !DILocation(line: 98, column: 27, scope: !469)
!562 = !DILocation(line: 0, scope: !134, inlinedAt: !563)
!563 = distinct !DILocation(line: 98, column: 27, scope: !469)
!564 = !DILocation(line: 85, column: 40, scope: !134, inlinedAt: !563)
!565 = !DILocation(line: 85, column: 65, scope: !134, inlinedAt: !563)
!566 = !DILocation(line: 85, column: 19, scope: !134, inlinedAt: !563)
!567 = !DILocation(line: 98, column: 58, scope: !469)
!568 = !DILocation(line: 98, column: 24, scope: !469)
!569 = !DILocation(line: 0, scope: !106, inlinedAt: !570)
!570 = distinct !DILocation(line: 99, column: 46, scope: !469)
!571 = !DILocation(line: 78, column: 16, scope: !113, inlinedAt: !570)
!572 = !DILocation(line: 78, column: 15, scope: !106, inlinedAt: !570)
!573 = !DILocation(line: 80, column: 25, scope: !106, inlinedAt: !570)
!574 = !DILocation(line: 80, column: 11, scope: !106, inlinedAt: !570)
!575 = !DILocation(line: 100, column: 15, scope: !506)
!576 = !DILocation(line: 100, column: 15, scope: !469)
!577 = !DILocation(line: 101, column: 38, scope: !506)
!578 = !DILocation(line: 101, column: 26, scope: !506)
!579 = !DILocation(line: 101, column: 13, scope: !506)
!580 = !DILocation(line: 102, column: 24, scope: !469)
!581 = !DILocation(line: 103, column: 11, scope: !469)
!582 = !DILocation(line: 103, column: 18, scope: !469)
!583 = !DILocation(line: 0, scope: !515, inlinedAt: !584)
!584 = distinct !DILocation(line: 103, column: 18, scope: !469)
!585 = !DILocation(line: 71, column: 24, scope: !522, inlinedAt: !584)
!586 = !DILocation(line: 71, column: 30, scope: !522, inlinedAt: !584)
!587 = !DILocation(line: 71, column: 15, scope: !515, inlinedAt: !584)
!588 = !DILocation(line: 0, scope: !526, inlinedAt: !589)
!589 = distinct !DILocation(line: 73, column: 11, scope: !515, inlinedAt: !584)
!590 = !DILocation(line: 67, column: 18, scope: !526, inlinedAt: !589)
!591 = !DILocation(line: 67, column: 24, scope: !526, inlinedAt: !589)
!592 = !DILocation(line: 74, column: 11, scope: !515, inlinedAt: !584)
!593 = distinct !{!593, !581, !594, !364, !365}
!594 = !DILocation(line: 104, column: 11, scope: !469)
!595 = !DILocation(line: 105, column: 9, scope: !469)
!596 = !DILocation(line: 94, column: 56, scope: !469)
!597 = !DILocation(line: 95, column: 22, scope: !485)
!598 = !DILocation(line: 95, column: 28, scope: !485)
!599 = !DILocation(line: 95, column: 15, scope: !469)
!600 = !DISubprogram(name: "__ebpfos_koperation_test_fail", scope: !10, file: !10, line: 52, type: !232, flags: DIFlagPrototyped, spFlags: DISPFlagOptimized)
!601 = !DILocation(line: 0, scope: !526)
!602 = !DILocation(line: 67, column: 18, scope: !526)
!603 = !DILocation(line: 67, column: 24, scope: !526)
!604 = !DILocation(line: 68, column: 9, scope: !526)
!605 = distinct !{!605, !364}
!606 = distinct !{!606}
