%struct.ext4_inode_info = type { [15 x i32], i32, i64, i32, i32, i64, %struct.rw_semaphore, %union.anon.190, %struct.list_head, %struct.list_head, i32, i32, ptr, %struct.spinlock, %struct.spinlock, i64, %struct.rw_semaphore, %struct.inode, ptr, %struct.mapping_metadata_bhs, %struct.timespec64, %struct.atomic_t, i32, %struct.rb_root, %struct.rwlock, %struct.ext4_es_tree, %struct.rwlock, %struct.list_head, i32, i32, i32, i64, i32, %struct.ext4_pending_tree, i16, i16, i16, %struct.spinlock, %struct.spinlock, %struct.list_head, %struct.work_struct, i32, i32, i32, %struct.kprojid_t }
define internal ptr @ext4_alloc_inode(ptr noundef %0) #1 align 16 !dbg !62494 !ebpfos.source.scopes !62504 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !62496, metadata !DIExpression()), !dbg !62506
  tail call void @llvm.dbg.value(metadata ptr null, metadata !62497, metadata !DIExpression()), !dbg !62506
  tail call void @llvm.dbg.value(metadata ptr null, metadata !62498, metadata !DIExpression()), !dbg !62507
  %2 = load ptr, ptr @ext4_inode_cachep, align 8, !dbg !62508
  %3 = getelementptr inbounds %struct.super_block, ptr %0, i64 0, i32 52, !dbg !62508
  %4 = tail call noalias align 8 ptr @kmem_cache_alloc_lru_noprof(ptr noundef %2, ptr noundef %3, i32 noundef 3136) #28, !dbg !62508
  tail call void @llvm.dbg.value(metadata ptr %4, metadata !62498, metadata !DIExpression()), !dbg !62507
  tail call void @llvm.dbg.value(metadata ptr %4, metadata !62498, metadata !DIExpression()), !dbg !62507
  tail call void @llvm.dbg.value(metadata ptr %4, metadata !62497, metadata !DIExpression()), !dbg !62506
  %5 = icmp eq ptr %4, null, !dbg !62509
  br i1 %5, label %40, label %6, !dbg !62511

6:                                                ; preds = %1
  %7 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 17, !dbg !62512
  tail call void @llvm.dbg.value(metadata ptr %7, metadata !62513, metadata !DIExpression()), !dbg !62520
  tail call void @llvm.dbg.value(metadata i64 1, metadata !62519, metadata !DIExpression()), !dbg !62520
  tail call void @llvm.dbg.value(metadata ptr %7, metadata !62522, metadata !DIExpression()), !dbg !62526
  tail call void @llvm.dbg.value(metadata i64 2, metadata !62525, metadata !DIExpression()), !dbg !62526
  %8 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 17, i32 35, !dbg !62528
  call void @llvm.dbg.value(metadata ptr %8, metadata !61827, metadata !DIExpression()), !dbg !62529
  call void @llvm.dbg.value(metadata i64 2, metadata !61833, metadata !DIExpression()), !dbg !62529
  call void @llvm.dbg.value(metadata ptr %8, metadata !61836, metadata !DIExpression()), !dbg !62531
  call void @llvm.dbg.value(metadata i64 2, metadata !61839, metadata !DIExpression()), !dbg !62531
  tail call void @llvm.dbg.value(metadata ptr %8, metadata !61842, metadata !DIExpression()), !dbg !62533
  tail call void @llvm.dbg.value(metadata i64 2, metadata !61846, metadata !DIExpression()), !dbg !62533
  store volatile i64 2, ptr %8, align 8, !dbg !62535
  %9 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 5, !dbg !62536
  store i64 0, ptr %9, align 8, !dbg !62537
  %10 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 13, !dbg !62538
  store i32 0, ptr %10, align 8, !dbg !62538
  %11 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 23, !dbg !62540
  store ptr null, ptr %11, align 8, !dbg !62541
  %12 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 21, !dbg !62542
  call void @llvm.dbg.value(metadata ptr %12, metadata !58891, metadata !DIExpression()), !dbg !62543
  call void @llvm.dbg.value(metadata i32 0, metadata !58896, metadata !DIExpression()), !dbg !62543
  call void @llvm.dbg.value(metadata ptr %12, metadata !58899, metadata !DIExpression()), !dbg !62545
  call void @llvm.dbg.value(metadata i32 0, metadata !58902, metadata !DIExpression()), !dbg !62545
  tail call void @llvm.dbg.value(metadata ptr %12, metadata !58905, metadata !DIExpression()), !dbg !62547
  tail call void @llvm.dbg.value(metadata i32 0, metadata !58908, metadata !DIExpression()), !dbg !62547
  store volatile i32 0, ptr %12, align 8, !dbg !62549
  %13 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 24, !dbg !62550
  store i32 0, ptr %13, align 8, !dbg !62550
  %14 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 24, i32 0, i32 1, !dbg !62550
  store i32 0, ptr %14, align 4, !dbg !62550
  %15 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 25, !dbg !62552
  tail call void @ext4_es_init_tree(ptr noundef %15) #28, !dbg !62553
  %16 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 26, !dbg !62554
  store i32 0, ptr %16, align 8, !dbg !62554
  %17 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 26, i32 0, i32 1, !dbg !62554
  store i32 0, ptr %17, align 4, !dbg !62554
  %18 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 27, !dbg !62556
  tail call void @llvm.dbg.value(metadata ptr %18, metadata !52640, metadata !DIExpression()), !dbg !62557
  store volatile ptr %18, ptr %18, align 8, !dbg !62559
  %19 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 27, i32 1, !dbg !62560
  store volatile ptr %18, ptr %19, align 8, !dbg !62560
  %20 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 28, !dbg !62561
  store i32 0, ptr %20, align 8, !dbg !62562
  %21 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 29, !dbg !62563
  store i32 0, ptr %21, align 4, !dbg !62564
  %22 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 30, !dbg !62565
  store i32 0, ptr %22, align 8, !dbg !62566
  %23 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 31, !dbg !62567
  store i64 0, ptr %23, align 8, !dbg !62568
  %24 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 22, !dbg !62569
  store i32 0, ptr %24, align 4, !dbg !62570
  %25 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 37, !dbg !62571
  store i32 0, ptr %25, align 8, !dbg !62571
  %26 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 33, !dbg !62573
  tail call void @ext4_init_pending_tree(ptr noundef %26) #28, !dbg !62574
  %27 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 18, !dbg !62575
  store ptr null, ptr %27, align 8, !dbg !62576
  %28 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 39, !dbg !62577
  tail call void @llvm.dbg.value(metadata ptr %28, metadata !52640, metadata !DIExpression()), !dbg !62578
  store volatile ptr %28, ptr %28, align 8, !dbg !62580
  %29 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 39, i32 1, !dbg !62581
  store volatile ptr %28, ptr %29, align 8, !dbg !62581
  %30 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 38, !dbg !62582
  store i32 0, ptr %30, align 4, !dbg !62582
  %31 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 41, !dbg !62584
  store i32 0, ptr %31, align 8, !dbg !62585
  %32 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 42, !dbg !62586
  store i32 0, ptr %32, align 4, !dbg !62587
  %33 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 40, !dbg !62588
  store i64 4503599625273344, ptr %33, align 8, !dbg !62588
  %34 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 40, i32 1, !dbg !62588
  tail call void @llvm.dbg.value(metadata ptr %34, metadata !52640, metadata !DIExpression()), !dbg !62591
  store volatile ptr %34, ptr %34, align 8, !dbg !62592
  %35 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 40, i32 1, i32 1, !dbg !62593
  store volatile ptr %34, ptr %35, align 8, !dbg !62593
  %36 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 40, i32 2, !dbg !62588
  store ptr @ext4_end_io_rsv_work, ptr %36, align 8, !dbg !62588
  tail call void @ext4_fc_init_inode(ptr noundef %7) #28, !dbg !62594
  %37 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 14, !dbg !62595
  store i32 0, ptr %37, align 4, !dbg !62595
  %38 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 19, !dbg !62597
  %39 = getelementptr inbounds %struct.ext4_inode_info, ptr %4, i64 0, i32 17, i32 43, !dbg !62598
  tail call void @mmb_init(ptr noundef %38, ptr noundef %39) #28, !dbg !62599
  br label %40, !dbg !62600

40:                                               ; preds = %6, %1
  %41 = phi ptr [ %7, %6 ], [ null, %1 ], !dbg !62506
  ret ptr %41, !dbg !62601
}
define internal void @init_once.20843(ptr noundef %0) #1 align 16 !dbg !30139 !ebpfos.source.scopes !63953 {
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !30141, metadata !DIExpression()), !dbg !63955
  tail call void @llvm.dbg.value(metadata ptr %0, metadata !30142, metadata !DIExpression()), !dbg !63955
  %2 = getelementptr inbounds %struct.ext4_inode_info, ptr %0, i64 0, i32 7, !dbg !63956
  tail call void @llvm.dbg.value(metadata ptr %2, metadata !52640, metadata !DIExpression()), !dbg !63957
  store volatile ptr %2, ptr %2, align 8, !dbg !63959
  %3 = getelementptr inbounds %struct.ext4_inode_info, ptr %0, i64 0, i32 7, i32 0, i32 1, !dbg !63960
  store volatile ptr %2, ptr %3, align 8, !dbg !63960
  %4 = getelementptr inbounds %struct.ext4_inode_info, ptr %0, i64 0, i32 6, !dbg !63961
  tail call void @__init_rwsem(ptr noundef %4, ptr nonnull poison, ptr nonnull poison) #28, !dbg !63961
  %5 = getelementptr inbounds %struct.ext4_inode_info, ptr %0, i64 0, i32 16, !dbg !63963
  tail call void @__init_rwsem(ptr noundef %5, ptr nonnull poison, ptr nonnull poison) #28, !dbg !63963
  %6 = getelementptr inbounds %struct.ext4_inode_info, ptr %0, i64 0, i32 17, !dbg !63965
  tail call void @inode_init_once(ptr noundef %6) #28, !dbg !63966
  tail call void @ext4_fc_init_inode(ptr noundef %6) #28, !dbg !63967
  ret void, !dbg !63968
}
