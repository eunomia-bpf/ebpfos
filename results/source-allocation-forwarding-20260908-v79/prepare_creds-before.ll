define dso_local ptr @prepare_creds() local_unnamed_addr #0 !dbg !1617529 {
  %ebpfos.percpu.pointer = load ptr, ptr @__ebpfos_percpu_pointer_root_current_task, align 8, !dbg !1617560
  %ebpfos.percpu.pointer.bits = ptrtoint ptr %ebpfos.percpu.pointer to i64, !dbg !1617560
  %1 = inttoptr i64 %ebpfos.percpu.pointer.bits to ptr, !dbg !1617560
  %2 = call ptr @__ebpfos_generated_runtime_pointer_load_align_8(ptr @cred_jar), !dbg !1617562
  %3 = tail call noalias align 8 ptr @kmem_cache_alloc_noprof(ptr noundef %2, i32 noundef 3264) #190, !dbg !1617562
  %4 = icmp eq ptr %3, null, !dbg !1617563
  br i1 %4, label %69, label %5, !dbg !1617565

5:                                                ; preds = %0
  %6 = getelementptr inbounds %struct.task_struct, ptr %1, i64 0, i32 81, !dbg !1617566
  %7 = load ptr, ptr %6, align 16, !dbg !1617566
  tail call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 8 dereferenceable(136) %3, ptr noundef align 8 dereferenceable(136) %7, i64 136, i1 false), !dbg !1617567
  %8 = getelementptr inbounds %struct.cred, ptr %3, i64 0, i32 19, !dbg !1617568
  store i32 0, ptr %8, align 8, !dbg !1617569
  store volatile i64 1, ptr %3, align 8, !dbg !1617570
  %9 = getelementptr inbounds %struct.cred, ptr %3, i64 0, i32 18, !dbg !1617596
  %10 = load ptr, ptr %9, align 8, !dbg !1617596
  %11 = tail call i32 @__ebpfos_koperation_62ef08592539144f763c1d9fc5ac68a1b600864a1df2489e167306708a128059(ptr %10, i32 1, ptr %10) #185, !dbg !1617597, !srcloc !1428911
  %12 = icmp eq i32 %11, 0, !dbg !1617637
  br i1 %12, label %17, label %13, !dbg !1617639, !prof !1304578

13:                                               ; preds = %5
  %14 = add i32 %11, 1, !dbg !1617640
  %15 = or i32 %14, %11, !dbg !1617640
  %16 = icmp sgt i32 %15, -1, !dbg !1617640
  br i1 %16, label %19, label %17, !dbg !1617642, !prof !1303119

17:                                               ; preds = %13, %5
  %18 = phi i32 [ 2, %5 ], [ 1, %13 ]
  tail call void @refcount_warn_saturate(ptr noundef %10, i32 noundef %18) #190, !dbg !1617643
  br label %19, !dbg !1617644

19:                                               ; preds = %17, %13
  %20 = getelementptr inbounds %struct.cred, ptr %3, i64 0, i32 15, !dbg !1617645
  %21 = load ptr, ptr %20, align 8, !dbg !1617645
  %22 = tail call i32 @__ebpfos_koperation_62ef08592539144f763c1d9fc5ac68a1b600864a1df2489e167306708a128059(ptr %21, i32 1, ptr %21) #185, !dbg !1617646, !srcloc !1428911
  %23 = icmp eq i32 %22, 0, !dbg !1617659
  br i1 %23, label %28, label %24, !dbg !1617660, !prof !1304578

24:                                               ; preds = %19
  %25 = add i32 %22, 1, !dbg !1617661
  %26 = or i32 %25, %22, !dbg !1617661
  %27 = icmp sgt i32 %26, -1, !dbg !1617661
  br i1 %27, label %30, label %28, !dbg !1617662, !prof !1303119

28:                                               ; preds = %24, %19
  %29 = phi i32 [ 2, %19 ], [ 1, %24 ]
  tail call void @refcount_warn_saturate(ptr noundef %21, i32 noundef %29) #190, !dbg !1617663
  br label %30, !dbg !1617664

30:                                               ; preds = %28, %24
  %31 = getelementptr inbounds %struct.cred, ptr %3, i64 0, i32 17, !dbg !1617665
  %32 = load ptr, ptr %31, align 8, !dbg !1617665
  %33 = getelementptr inbounds %struct.ucounts, ptr %32, i64 0, i32 4, !dbg !1617666
  %34 = tail call i8 @__ebpfos_koperation_21d9d50d6d0bda2d824c20b3321821f6b43351fbfa01babaf5f211fae432c48d(ptr %33, i32 1, ptr %33) #185, !dbg !1617674, !srcloc !1617702
  %35 = icmp ult i8 %34, 2, !dbg !1617674
  tail call void @llvm.assume(i1 %35), !dbg !1617674
  %36 = icmp eq i8 %34, 0, !dbg !1617674
  br i1 %36, label %41, label %37, !dbg !1617703, !prof !1303119

37:                                               ; preds = %30
  %38 = tail call zeroext i1 @rcuref_get_slowpath(ptr noundef %33) #190, !dbg !1617704
  %39 = freeze i1 %38
  br i1 %39, label %41, label %40, !dbg !1617705

40:                                               ; preds = %37
  store ptr null, ptr %31, align 8, !dbg !1617706
  br label %43, !dbg !1617707

41:                                               ; preds = %37, %30
  store ptr %32, ptr %31, align 8, !dbg !1617706
  %42 = icmp eq ptr %32, null, !dbg !1617708
  br i1 %42, label %43, label %69, !dbg !1617707

43:                                               ; preds = %41, %40
  %44 = load volatile i64, ptr %3, align 8, !dbg !1617710
  %45 = icmp slt i64 %44, 1, !dbg !1617721
  br i1 %45, label %46, label %47, !dbg !1617722, !prof !1304578

46:                                               ; preds = %43
  tail call void @__ebpfos_koperation_47b130c25bf858f7557565b3918e5288e90f3a9d6f86a0f00ac111c152663c0e() #185, !dbg !1617723, !srcloc !1617725
  unreachable, !dbg !1617723

47:                                               ; preds = %43
  %48 = atomicrmw volatile sub ptr %3, i64 1 seq_cst, align 8, !dbg !1617726
  %ebpfos.atomic.new = sub i64 %48, 1, !dbg !1617726
  %ebpfos.atomic.zero = icmp eq i64 %ebpfos.atomic.new, 0, !dbg !1617726
  %ebpfos.atomic.flag = zext i1 %ebpfos.atomic.zero to i8, !dbg !1617726
  %49 = icmp ult i8 %ebpfos.atomic.flag, 2, !dbg !1617726
  tail call void @llvm.assume(i1 %49), !dbg !1617726
  %50 = icmp eq i8 %ebpfos.atomic.flag, 0, !dbg !1617726
  br i1 %50, label %69, label %51, !dbg !1617733

51:                                               ; preds = %47
  %52 = load volatile i64, ptr %3, align 8, !dbg !1617734
  %53 = icmp eq i64 %52, 0, !dbg !1617740
  br i1 %53, label %55, label %54, !dbg !1617741, !prof !1303119

54:                                               ; preds = %51
  tail call void @__ebpfos_koperation_47b130c25bf858f7557565b3918e5288e90f3a9d6f86a0f00ac111c152663c0e() #185, !dbg !1617742, !srcloc !1378758
  unreachable, !dbg !1617742

55:                                               ; preds = %51
  %56 = load ptr, ptr %6, align 16, !dbg !1617743
  %57 = icmp eq ptr %56, %3, !dbg !1617743
  br i1 %57, label %58, label %59, !dbg !1617744, !prof !1304578

58:                                               ; preds = %55
  tail call void @__ebpfos_koperation_47b130c25bf858f7557565b3918e5288e90f3a9d6f86a0f00ac111c152663c0e() #185, !dbg !1617745, !srcloc !1378777
  unreachable, !dbg !1617745

59:                                               ; preds = %55
  %60 = getelementptr inbounds %struct.task_struct, ptr %1, i64 0, i32 80, !dbg !1617746
  %61 = load ptr, ptr %60, align 8, !dbg !1617746
  %62 = icmp eq ptr %61, %3, !dbg !1617746
  br i1 %62, label %63, label %64, !dbg !1617747, !prof !1304578

63:                                               ; preds = %59
  tail call void @__ebpfos_koperation_47b130c25bf858f7557565b3918e5288e90f3a9d6f86a0f00ac111c152663c0e() #185, !dbg !1617748, !srcloc !1378784
  unreachable, !dbg !1617748

64:                                               ; preds = %59
  %65 = load i32, ptr %8, align 8, !dbg !1617749
  %66 = icmp eq i32 %65, 0, !dbg !1617750
  br i1 %66, label %68, label %67, !dbg !1617751

67:                                               ; preds = %64
  tail call void @put_cred_rcu(ptr noundef %8) #189, !dbg !1617752
  br label %69, !dbg !1617752

68:                                               ; preds = %64
  tail call void @call_rcu(ptr noundef %8, ptr noundef nonnull @put_cred_rcu) #190, !dbg !1617753
  br label %69

69:                                               ; preds = %68, %67, %47, %41, %0
  %70 = phi ptr [ null, %0 ], [ %3, %41 ], [ null, %47 ], [ null, %67 ], [ null, %68 ], !dbg !1617754
  ret ptr %70, !dbg !1617755
}
