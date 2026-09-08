define internal fastcc ptr @alloc_fs_context(ptr noundef %0, ptr noundef %1, i32 noundef %2, i32 noundef %3, i32 noundef %4) unnamed_addr #0 !dbg !481260 {
  %6 = load ptr, ptr getelementptr inbounds ([1 x [14 x ptr]], ptr @kmalloc_caches, i64 0, i64 0, i64 2), align 16, !dbg !1656636
  %7 = tail call fastcc noalias noundef align 8 dereferenceable_or_null(144) ptr @slab_alloc_node(ptr noundef %6, i32 noundef 4197824, i32 noundef -1, i64 noundef 144) #189, !dbg !1656650
  %8 = icmp eq ptr %7, null, !dbg !1656652
  br i1 %8, label %63, label %9, !dbg !1656654

9:                                                ; preds = %5
  %10 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 16, !dbg !1656655
  %11 = load i32, ptr %10, align 4, !dbg !1656656
  %12 = and i32 %4, 255, !dbg !1656656
  %13 = and i32 %11, -256, !dbg !1656656
  %14 = or disjoint i32 %13, %12, !dbg !1656656
  store i32 %14, ptr %10, align 4, !dbg !1656656
  %15 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 13, !dbg !1656657
  store i32 %2, ptr %15, align 8, !dbg !1656658
  %16 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 14, !dbg !1656659
  store i32 %3, ptr %16, align 4, !dbg !1656660
  %17 = tail call ptr @get_filesystem(ptr noundef %0) #190, !dbg !1656661
  %18 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 2, !dbg !1656662
  store ptr %17, ptr %18, align 8, !dbg !1656663
  %ebpfos.percpu.pointer = load ptr, ptr @__ebpfos_percpu_pointer_root_current_task, align 8, !dbg !1656664
  %ebpfos.percpu.pointer.bits = ptrtoint ptr %ebpfos.percpu.pointer to i64, !dbg !1656664
  %19 = inttoptr i64 %ebpfos.percpu.pointer.bits to ptr, !dbg !1656664
  %20 = getelementptr inbounds %struct.task_struct, ptr %19, i64 0, i32 81, !dbg !1656677
  %21 = load ptr, ptr %20, align 16, !dbg !1656677
  %22 = icmp eq ptr %21, null, !dbg !1656678
  br i1 %22, label %26, label %23, !dbg !1656694

23:                                               ; preds = %9
  %24 = getelementptr inbounds %struct.cred, ptr %21, i64 0, i32 19, !dbg !1656695
  store i32 0, ptr %24, align 8, !dbg !1656696
  %25 = atomicrmw volatile add ptr %21, i64 1 seq_cst, align 8, !dbg !1656697
  br label %26, !dbg !1656722

26:                                               ; preds = %23, %9
  %27 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 8, !dbg !1656723
  store ptr %21, ptr %27, align 8, !dbg !1656724
  %28 = getelementptr inbounds %struct.task_struct, ptr %19, i64 0, i32 86, !dbg !1656725
  %29 = load ptr, ptr %28, align 64, !dbg !1656725
  %30 = getelementptr inbounds %struct.nsproxy, ptr %29, i64 0, i32 5, !dbg !1656726
  %31 = load ptr, ptr %30, align 8, !dbg !1656726
  %32 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 7, !dbg !1656727
  store ptr %31, ptr %32, align 8, !dbg !1656728
  %33 = load ptr, ptr %0, align 8, !dbg !1656729
  %34 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 9, !dbg !1656730
  store ptr %33, ptr %34, align 8, !dbg !1656731
  %35 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 1, !dbg !1656732
  tail call void @mutex_init_generic(ptr noundef %35) #190, !dbg !1656734
  switch i32 %4, label %50 [
    i32 0, label %36
    i32 1, label %38
    i32 2, label %40
  ], !dbg !1656744

36:                                               ; preds = %26
  %37 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 6, !dbg !1656745
  store ptr @init_user_ns, ptr %37, align 8, !dbg !1656747
  br label %51, !dbg !1656748

38:                                               ; preds = %26
  %39 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 6, !dbg !1656749
  store ptr @init_user_ns, ptr %39, align 8, !dbg !1656750
  br label %51, !dbg !1656751

40:                                               ; preds = %26
  %41 = getelementptr inbounds %struct.dentry, ptr %1, i64 0, i32 8, !dbg !1656752
  %42 = load ptr, ptr %41, align 8, !dbg !1656752
  %43 = getelementptr inbounds %struct.super_block, ptr %42, i64 0, i32 16, !dbg !1656753
  tail call void @__ebpfos_koperation_3afa8ac4f260838a60c03ee1efe592998bd69a001d362e94327e9892e6c31491(ptr %43, ptr %43) #185, !dbg !1656754, !srcloc !1656769
  %44 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 6, !dbg !1656770
  store ptr @init_user_ns, ptr %44, align 8, !dbg !1656771
  %45 = icmp eq ptr %1, null, !dbg !1656772
  br i1 %45, label %48, label %46, !dbg !1656780

46:                                               ; preds = %40
  %47 = getelementptr inbounds %struct.dentry, ptr %1, i64 0, i32 11, !dbg !1656781
  tail call void @lockref_get(ptr noundef %47) #190, !dbg !1656782
  br label %48, !dbg !1656782

48:                                               ; preds = %46, %40
  %49 = getelementptr inbounds %struct.fs_context, ptr %7, i64 0, i32 5, !dbg !1656783
  store ptr %1, ptr %49, align 8, !dbg !1656784
  br label %51, !dbg !1656785

50:                                               ; preds = %26
  unreachable

51:                                               ; preds = %48, %38, %36
  %52 = load ptr, ptr %18, align 8, !dbg !1656786
  %53 = getelementptr inbounds %struct.file_system_type, ptr %52, i64 0, i32 2, !dbg !1656787
  %54 = load ptr, ptr %53, align 8, !dbg !1656787
  %55 = tail call i32 %54(ptr noundef nonnull %7) #190, !dbg !1656788
  %56 = icmp slt i32 %55, 0, !dbg !1656789
  br i1 %56, label %60, label %57, !dbg !1656791

57:                                               ; preds = %51
  %58 = load i32, ptr %10, align 4, !dbg !1656792
  %59 = or i32 %58, 65536, !dbg !1656792
  store i32 %59, ptr %10, align 4, !dbg !1656792
  br label %63, !dbg !1656793

60:                                               ; preds = %51
  tail call void @put_fs_context(ptr noundef nonnull %7) #189, !dbg !1656794
  %61 = sext i32 %55 to i64, !dbg !1656795
  %62 = inttoptr i64 %61 to ptr, !dbg !1656796
  br label %63, !dbg !1656801

63:                                               ; preds = %60, %57, %5
  %64 = phi ptr [ %62, %60 ], [ %7, %57 ], [ inttoptr (i64 -12 to ptr), %5 ], !dbg !1656802
  ret ptr %64, !dbg !1656803
}
