define internal fastcc ptr @alloc_fs_context(ptr noundef %0, ptr noundef %1, i32 noundef %2, i32 noundef %3, i32 noundef %4) unnamed_addr #0 !dbg !481260 {
  %6 = load ptr, ptr getelementptr inbounds ([1 x [14 x ptr]], ptr @kmalloc_caches, i64 0, i64 0, i64 2), align 16, !dbg !1656334
  %7 = tail call noalias noundef align 8 dereferenceable_or_null(144) ptr @__kmalloc_cache_noprof(ptr noundef %6, i32 noundef 4197824, i64 noundef 144) #188, !dbg !1656348
  %8 = icmp eq ptr %7, null, !dbg !1656349
  br i1 %8, label %62, label %9, !dbg !1656351

9:                                                ; preds = %5
  %10 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 16, !dbg !1656352
  %11 = load i32, ptr %10, align 4, !dbg !1656353
  %12 = and i32 %4, 255, !dbg !1656353
  %13 = and i32 %11, -256, !dbg !1656353
  %14 = or disjoint i32 %13, %12, !dbg !1656353
  store i32 %14, ptr %10, align 4, !dbg !1656353
  %15 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 13, !dbg !1656354
  store i32 %2, ptr %15, align 8, !dbg !1656355
  %16 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 14, !dbg !1656356
  store i32 %3, ptr %16, align 4, !dbg !1656357
  %17 = tail call ptr @get_filesystem(ptr noundef %0) #183, !dbg !1656358
  %18 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 2, !dbg !1656359
  store ptr %17, ptr %18, align 8, !dbg !1656360
  %ebpfos.percpu.pointer = load ptr, ptr @__ebpfos_percpu_pointer_root_current_task, align 8, !dbg !1656361
  %ebpfos.percpu.pointer.bits = ptrtoint ptr %ebpfos.percpu.pointer to i64, !dbg !1656361
  %19 = inttoptr i64 %ebpfos.percpu.pointer.bits to ptr, !dbg !1656361
  %20 = getelementptr inbounds %struct.task_struct, ptr %19, i64 0, i32 81, !dbg !1656374
  %21 = load ptr, ptr %20, align 16, !dbg !1656374
  %22 = icmp eq ptr %21, null, !dbg !1656375
  br i1 %22, label %25, label %23, !dbg !1656391

23:                                               ; preds = %9
  %24 = getelementptr inbounds %struct.cred, ptr %21, i64 0, i32 19, !dbg !1656392
  store i32 0, ptr %24, align 8, !dbg !1656393
  tail call void @__ebpfos_koperation_6fba15f9b4c44bf51cb2ce5e77b2f7c00d15d0ba9bb451ce6a571a745da7d6d9(ptr nonnull %21, i64 1, ptr nonnull %21) #178, !dbg !1656394, !srcloc !1656419
  br label %25, !dbg !1656420

25:                                               ; preds = %23, %9
  %26 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 8, !dbg !1656421
  store ptr %21, ptr %26, align 8, !dbg !1656422
  %27 = getelementptr inbounds %struct.task_struct, ptr %19, i64 0, i32 86, !dbg !1656423
  %28 = load ptr, ptr %27, align 64, !dbg !1656423
  %29 = getelementptr inbounds %struct.nsproxy, ptr %28, i64 0, i32 5, !dbg !1656424
  %30 = load ptr, ptr %29, align 8, !dbg !1656424
  %31 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 7, !dbg !1656425
  store ptr %30, ptr %31, align 8, !dbg !1656426
  %32 = load ptr, ptr %0, align 8, !dbg !1656427
  %33 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 9, !dbg !1656428
  store ptr %32, ptr %33, align 8, !dbg !1656429
  %34 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 1, !dbg !1656430
  tail call void @mutex_init_generic(ptr noundef %34) #183, !dbg !1656432
  switch i32 %4, label %49 [
    i32 0, label %35
    i32 1, label %37
    i32 2, label %39
  ], !dbg !1656442

35:                                               ; preds = %25
  %36 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 6, !dbg !1656443
  store ptr @init_user_ns, ptr %36, align 8, !dbg !1656445
  br label %50, !dbg !1656446

37:                                               ; preds = %25
  %38 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 6, !dbg !1656447
  store ptr @init_user_ns, ptr %38, align 8, !dbg !1656448
  br label %50, !dbg !1656449

39:                                               ; preds = %25
  %40 = getelementptr inbounds %struct.dentry, ptr %1, i64 0, i32 8, !dbg !1656450
  %41 = load ptr, ptr %40, align 8, !dbg !1656450
  %42 = getelementptr inbounds %struct.super_block, ptr %41, i64 0, i32 16, !dbg !1656451
  tail call void @__ebpfos_koperation_3afa8ac4f260838a60c03ee1efe592998bd69a001d362e94327e9892e6c31491(ptr %42, ptr %42) #178, !dbg !1656452, !srcloc !1656467
  %43 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 6, !dbg !1656468
  store ptr @init_user_ns, ptr %43, align 8, !dbg !1656469
  %44 = icmp eq ptr %1, null, !dbg !1656470
  br i1 %44, label %47, label %45, !dbg !1656478

45:                                               ; preds = %39
  %46 = getelementptr inbounds %struct.dentry, ptr %1, i64 0, i32 11, !dbg !1656479
  tail call void @lockref_get(ptr noundef %46) #183, !dbg !1656480
  br label %47, !dbg !1656480

47:                                               ; preds = %45, %39
  %48 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 5, !dbg !1656481
  store ptr %1, ptr %48, align 8, !dbg !1656482
  br label %50, !dbg !1656483

49:                                               ; preds = %25
  unreachable

50:                                               ; preds = %47, %37, %35
  %51 = load ptr, ptr %18, align 8, !dbg !1656484
  %52 = getelementptr inbounds %struct.file_system_type, ptr %51, i64 0, i32 2, !dbg !1656485
  %53 = load ptr, ptr %52, align 8, !dbg !1656485
  %54 = tail call i32 %53(ptr noundef nonnull %7) #183, !dbg !1656486
  %55 = icmp slt i32 %54, 0, !dbg !1656487
  br i1 %55, label %59, label %56, !dbg !1656489

56:                                               ; preds = %50
  %57 = load i32, ptr %10, align 4, !dbg !1656490
  %58 = or i32 %57, 65536, !dbg !1656490
  store i32 %58, ptr %10, align 4, !dbg !1656490
  br label %62, !dbg !1656491

59:                                               ; preds = %50
  tail call void @put_fs_context(ptr noundef nonnull %7) #182, !dbg !1656492
  %60 = sext i32 %54 to i64, !dbg !1656493
  %61 = inttoptr i64 %60 to ptr, !dbg !1656494
  br label %62, !dbg !1656499

62:                                               ; preds = %59, %56, %5
  %63 = phi ptr [ %61, %59 ], [ %7, %56 ], [ inttoptr (i64 -12 to ptr), %5 ], !dbg !1656500
  ret ptr %63, !dbg !1656501
}
