define dso_local ptr @prepare_creds() local_unnamed_addr #0 !dbg !1617765 {
  %ebpfos.percpu.pointer = load ptr, ptr @__ebpfos_percpu_pointer_root_current_task, align 8, !dbg !1617796
  %ebpfos.percpu.pointer.bits = ptrtoint ptr %ebpfos.percpu.pointer to i64, !dbg !1617796
  %1 = inttoptr i64 %ebpfos.percpu.pointer.bits to ptr, !dbg !1617796
  %2 = call ptr @__ebpfos_generated_runtime_pointer_load_align_8(ptr @cred_jar), !dbg !1617798
  %3 = getelementptr inbounds %struct.kmem_cache, ptr %2, i64 0, i32 4, !dbg !1617799
  %4 = load i32, ptr %3, align 4, !dbg !1617799
  %5 = zext i32 %4 to i64, !dbg !1617801
  %6 = tail call fastcc noalias align 8 ptr @slab_alloc_node(ptr noundef %2, i32 noundef 3264, i32 noundef -1, i64 noundef %5) #189, !dbg !1617802
  %7 = icmp eq ptr %6, null, !dbg !1617803
  br i1 %7, label %72, label %8, !dbg !1617805

8:                                                ; preds = %0
  %9 = getelementptr inbounds %struct.task_struct, ptr %1, i64 0, i32 81, !dbg !1617806
  %10 = load ptr, ptr %9, align 16, !dbg !1617806
  tail call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 8 dereferenceable(136) %6, ptr noundef align 8 dereferenceable(136) %10, i64 136, i1 false), !dbg !1617807
  %11 = getelementptr inbounds %struct.cred, ptr %6, i64 0, i32 19, !dbg !1617808
  store i32 0, ptr %11, align 8, !dbg !1617809
  store volatile i64 1, ptr %6, align 8, !dbg !1617810
  %12 = getelementptr inbounds %struct.cred, ptr %6, i64 0, i32 18, !dbg !1617836
  %13 = load ptr, ptr %12, align 8, !dbg !1617836
  %14 = tail call i32 @__ebpfos_koperation_62ef08592539144f763c1d9fc5ac68a1b600864a1df2489e167306708a128059(ptr %13, i32 1, ptr %13) #185, !dbg !1617837, !srcloc !1429017
  %15 = icmp eq i32 %14, 0, !dbg !1617877
  br i1 %15, label %20, label %16, !dbg !1617879, !prof !1304578

16:                                               ; preds = %8
  %17 = add i32 %14, 1, !dbg !1617880
  %18 = or i32 %17, %14, !dbg !1617880
  %19 = icmp sgt i32 %18, -1, !dbg !1617880
  br i1 %19, label %22, label %20, !dbg !1617882, !prof !1303119

20:                                               ; preds = %16, %8
  %21 = phi i32 [ 2, %8 ], [ 1, %16 ]
  tail call void @refcount_warn_saturate(ptr noundef %13, i32 noundef %21) #190, !dbg !1617883
  br label %22, !dbg !1617884

22:                                               ; preds = %20, %16
  %23 = getelementptr inbounds %struct.cred, ptr %6, i64 0, i32 15, !dbg !1617885
  %24 = load ptr, ptr %23, align 8, !dbg !1617885
  %25 = tail call i32 @__ebpfos_koperation_62ef08592539144f763c1d9fc5ac68a1b600864a1df2489e167306708a128059(ptr %24, i32 1, ptr %24) #185, !dbg !1617886, !srcloc !1429017
  %26 = icmp eq i32 %25, 0, !dbg !1617899
  br i1 %26, label %31, label %27, !dbg !1617900, !prof !1304578

27:                                               ; preds = %22
  %28 = add i32 %25, 1, !dbg !1617901
  %29 = or i32 %28, %25, !dbg !1617901
  %30 = icmp sgt i32 %29, -1, !dbg !1617901
  br i1 %30, label %33, label %31, !dbg !1617902, !prof !1303119

31:                                               ; preds = %27, %22
  %32 = phi i32 [ 2, %22 ], [ 1, %27 ]
  tail call void @refcount_warn_saturate(ptr noundef %24, i32 noundef %32) #190, !dbg !1617903
  br label %33, !dbg !1617904

33:                                               ; preds = %31, %27
  %34 = getelementptr inbounds %struct.cred, ptr %6, i64 0, i32 17, !dbg !1617905
  %35 = load ptr, ptr %34, align 8, !dbg !1617905
  %36 = getelementptr inbounds %struct.ucounts, ptr %35, i64 0, i32 4, !dbg !1617906
  %37 = tail call i8 @__ebpfos_koperation_21d9d50d6d0bda2d824c20b3321821f6b43351fbfa01babaf5f211fae432c48d(ptr %36, i32 1, ptr %36) #185, !dbg !1617914, !srcloc !1617942
  %38 = icmp ult i8 %37, 2, !dbg !1617914
  tail call void @llvm.assume(i1 %38), !dbg !1617914
  %39 = icmp eq i8 %37, 0, !dbg !1617914
  br i1 %39, label %44, label %40, !dbg !1617943, !prof !1303119

40:                                               ; preds = %33
  %41 = tail call zeroext i1 @rcuref_get_slowpath(ptr noundef %36) #190, !dbg !1617944
  %42 = freeze i1 %41
  br i1 %42, label %44, label %43, !dbg !1617945

43:                                               ; preds = %40
  store ptr null, ptr %34, align 8, !dbg !1617946
  br label %46, !dbg !1617947

44:                                               ; preds = %40, %33
  store ptr %35, ptr %34, align 8, !dbg !1617946
  %45 = icmp eq ptr %35, null, !dbg !1617948
  br i1 %45, label %46, label %72, !dbg !1617947

46:                                               ; preds = %44, %43
  %47 = load volatile i64, ptr %6, align 8, !dbg !1617950
  %48 = icmp slt i64 %47, 1, !dbg !1617961
  br i1 %48, label %49, label %50, !dbg !1617962, !prof !1304578

49:                                               ; preds = %46
  tail call void @__ebpfos_koperation_47b130c25bf858f7557565b3918e5288e90f3a9d6f86a0f00ac111c152663c0e() #185, !dbg !1617963, !srcloc !1617965
  unreachable, !dbg !1617963

50:                                               ; preds = %46
  %51 = atomicrmw volatile sub ptr %6, i64 1 seq_cst, align 8, !dbg !1617966
  %ebpfos.atomic.new = sub i64 %51, 1, !dbg !1617966
  %ebpfos.atomic.zero = icmp eq i64 %ebpfos.atomic.new, 0, !dbg !1617966
  %ebpfos.atomic.flag = zext i1 %ebpfos.atomic.zero to i8, !dbg !1617966
  %52 = icmp ult i8 %ebpfos.atomic.flag, 2, !dbg !1617966
  tail call void @llvm.assume(i1 %52), !dbg !1617966
  %53 = icmp eq i8 %ebpfos.atomic.flag, 0, !dbg !1617966
  br i1 %53, label %72, label %54, !dbg !1617973

54:                                               ; preds = %50
  %55 = load volatile i64, ptr %6, align 8, !dbg !1617974
  %56 = icmp eq i64 %55, 0, !dbg !1617980
  br i1 %56, label %58, label %57, !dbg !1617981, !prof !1303119

57:                                               ; preds = %54
  tail call void @__ebpfos_koperation_47b130c25bf858f7557565b3918e5288e90f3a9d6f86a0f00ac111c152663c0e() #185, !dbg !1617982, !srcloc !1378840
  unreachable, !dbg !1617982

58:                                               ; preds = %54
  %59 = load ptr, ptr %9, align 16, !dbg !1617983
  %60 = icmp eq ptr %59, %6, !dbg !1617983
  br i1 %60, label %61, label %62, !dbg !1617984, !prof !1304578

61:                                               ; preds = %58
  tail call void @__ebpfos_koperation_47b130c25bf858f7557565b3918e5288e90f3a9d6f86a0f00ac111c152663c0e() #185, !dbg !1617985, !srcloc !1378859
  unreachable, !dbg !1617985

62:                                               ; preds = %58
  %63 = getelementptr inbounds %struct.task_struct, ptr %1, i64 0, i32 80, !dbg !1617986
  %64 = load ptr, ptr %63, align 8, !dbg !1617986
  %65 = icmp eq ptr %64, %6, !dbg !1617986
  br i1 %65, label %66, label %67, !dbg !1617987, !prof !1304578

66:                                               ; preds = %62
  tail call void @__ebpfos_koperation_47b130c25bf858f7557565b3918e5288e90f3a9d6f86a0f00ac111c152663c0e() #185, !dbg !1617988, !srcloc !1378866
  unreachable, !dbg !1617988

67:                                               ; preds = %62
  %68 = load i32, ptr %11, align 8, !dbg !1617989
  %69 = icmp eq i32 %68, 0, !dbg !1617990
  br i1 %69, label %71, label %70, !dbg !1617991

70:                                               ; preds = %67
  tail call void @put_cred_rcu(ptr noundef %11) #189, !dbg !1617992
  br label %72, !dbg !1617992

71:                                               ; preds = %67
  tail call void @call_rcu(ptr noundef %11, ptr noundef nonnull @put_cred_rcu) #190, !dbg !1617993
  br label %72

72:                                               ; preds = %71, %70, %50, %44, %0
  %73 = phi ptr [ null, %0 ], [ %6, %44 ], [ null, %50 ], [ null, %70 ], [ null, %71 ], !dbg !1617994
  ret ptr %73, !dbg !1617995
}
