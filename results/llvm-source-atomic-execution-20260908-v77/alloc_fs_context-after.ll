define internal fastcc ptr @alloc_fs_context(ptr noundef %0, ptr noundef %1, i32 noundef %2, i32 noundef %3, i32 noundef %4) unnamed_addr #0 !dbg !481260 {
  %6 = load ptr, ptr getelementptr inbounds ([1 x [14 x ptr]], ptr @kmalloc_caches, i64 0, i64 0, i64 2), align 16, !dbg !1656328
  %7 = tail call noalias noundef align 8 dereferenceable_or_null(144) ptr @__kmalloc_cache_noprof(ptr noundef %6, i32 noundef 4197824, i64 noundef 144) #189, !dbg !1656342
  %8 = icmp eq ptr %7, null, !dbg !1656343
  br i1 %8, label %63, label %9, !dbg !1656345

9:                                                ; preds = %5
  %10 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 16, !dbg !1656346
  %11 = load i32, ptr %10, align 4, !dbg !1656347
  %12 = and i32 %4, 255, !dbg !1656347
  %13 = and i32 %11, -256, !dbg !1656347
  %14 = or disjoint i32 %13, %12, !dbg !1656347
  store i32 %14, ptr %10, align 4, !dbg !1656347
  %15 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 13, !dbg !1656348
  store i32 %2, ptr %15, align 8, !dbg !1656349
  %16 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 14, !dbg !1656350
  store i32 %3, ptr %16, align 4, !dbg !1656351
  %17 = tail call ptr @get_filesystem(ptr noundef %0) #184, !dbg !1656352
  %18 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 2, !dbg !1656353
  store ptr %17, ptr %18, align 8, !dbg !1656354
  %ebpfos.percpu.pointer = load ptr, ptr @__ebpfos_percpu_pointer_root_current_task, align 8, !dbg !1656355
  %ebpfos.percpu.pointer.bits = ptrtoint ptr %ebpfos.percpu.pointer to i64, !dbg !1656355
  %19 = inttoptr i64 %ebpfos.percpu.pointer.bits to ptr, !dbg !1656355
  %20 = getelementptr inbounds %struct.task_struct, ptr %19, i64 0, i32 81, !dbg !1656368
  %21 = load ptr, ptr %20, align 16, !dbg !1656368
  %22 = icmp eq ptr %21, null, !dbg !1656369
  br i1 %22, label %26, label %23, !dbg !1656385

23:                                               ; preds = %9
  %24 = getelementptr inbounds %struct.cred, ptr %21, i64 0, i32 19, !dbg !1656386
  store i32 0, ptr %24, align 8, !dbg !1656387
  %25 = atomicrmw volatile add ptr %21, i64 1 seq_cst, align 8, !dbg !1656388
  br label %26, !dbg !1656413

26:                                               ; preds = %23, %9
  %27 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 8, !dbg !1656414
  store ptr %21, ptr %27, align 8, !dbg !1656415
  %28 = getelementptr inbounds %struct.task_struct, ptr %19, i64 0, i32 86, !dbg !1656416
  %29 = load ptr, ptr %28, align 64, !dbg !1656416
  %30 = getelementptr inbounds %struct.nsproxy, ptr %29, i64 0, i32 5, !dbg !1656417
  %31 = load ptr, ptr %30, align 8, !dbg !1656417
  %32 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 7, !dbg !1656418
  store ptr %31, ptr %32, align 8, !dbg !1656419
  %33 = load ptr, ptr %0, align 8, !dbg !1656420
  %34 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 9, !dbg !1656421
  store ptr %33, ptr %34, align 8, !dbg !1656422
  %35 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 1, !dbg !1656423
  tail call void @mutex_init_generic(ptr noundef %35) #184, !dbg !1656425
  switch i32 %4, label %50 [
    i32 0, label %36
    i32 1, label %38
    i32 2, label %40
  ], !dbg !1656435

36:                                               ; preds = %26
  %37 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 6, !dbg !1656436
  store ptr @init_user_ns, ptr %37, align 8, !dbg !1656438
  br label %51, !dbg !1656439

38:                                               ; preds = %26
  %39 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 6, !dbg !1656440
  store ptr @init_user_ns, ptr %39, align 8, !dbg !1656441
  br label %51, !dbg !1656442

40:                                               ; preds = %26
  %41 = getelementptr inbounds %struct.dentry, ptr %1, i64 0, i32 8, !dbg !1656443
  %42 = load ptr, ptr %41, align 8, !dbg !1656443
  %43 = getelementptr inbounds %struct.super_block, ptr %42, i64 0, i32 16, !dbg !1656444
  tail call void @__ebpfos_koperation_3afa8ac4f260838a60c03ee1efe592998bd69a001d362e94327e9892e6c31491(ptr %43, ptr %43) #179, !dbg !1656445, !srcloc !1656460
  %44 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 6, !dbg !1656461
  store ptr @init_user_ns, ptr %44, align 8, !dbg !1656462
  %45 = icmp eq ptr %1, null, !dbg !1656463
  br i1 %45, label %48, label %46, !dbg !1656471

46:                                               ; preds = %40
  %47 = getelementptr inbounds %struct.dentry, ptr %1, i64 0, i32 11, !dbg !1656472
  tail call void @lockref_get(ptr noundef %47) #184, !dbg !1656473
  br label %48, !dbg !1656473

48:                                               ; preds = %46, %40
  %49 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 5, !dbg !1656474
  store ptr %1, ptr %49, align 8, !dbg !1656475
  br label %51, !dbg !1656476

50:                                               ; preds = %26
  unreachable

51:                                               ; preds = %48, %38, %36
  %52 = load ptr, ptr %18, align 8, !dbg !1656477
  %53 = getelementptr inbounds %struct.file_system_type, ptr %52, i64 0, i32 2, !dbg !1656478
  %54 = load ptr, ptr %53, align 8, !dbg !1656478
  %55 = tail call i32 %54(ptr noundef nonnull %7) #184, !dbg !1656479
  %56 = icmp slt i32 %55, 0, !dbg !1656480
  br i1 %56, label %60, label %57, !dbg !1656482

57:                                               ; preds = %51
  %58 = load i32, ptr %10, align 4, !dbg !1656483
  %59 = or i32 %58, 65536, !dbg !1656483
  store i32 %59, ptr %10, align 4, !dbg !1656483
  br label %63, !dbg !1656484

60:                                               ; preds = %51
  tail call void @put_fs_context(ptr noundef nonnull %7) #183, !dbg !1656485
  %61 = sext i32 %55 to i64, !dbg !1656486
  %62 = inttoptr i64 %61 to ptr, !dbg !1656487
  br label %63, !dbg !1656492

63:                                               ; preds = %60, %57, %5
  %64 = phi ptr [ %62, %60 ], [ %7, %57 ], [ inttoptr (i64 -12 to ptr), %5 ], !dbg !1656493
  ret ptr %64, !dbg !1656494
}
