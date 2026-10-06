target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"
%struct.box = type { ptr, i32 }
%struct.list_head = type { ptr, ptr }
%struct.refcount = type { i32 }
%struct.nested = type { i32, %struct.list_head, %struct.refcount }
@cpu_data = global i32 0, section ".data..percpu"
@global_counter = global i32 0
declare ptr @kmalloc(i64)
declare void @kfree(ptr)
declare void @_raw_spin_lock_irqsave(ptr)
declare void @_raw_spin_unlock_irqrestore(ptr)
declare void @rcu_read_lock()
declare void @rcu_read_unlock()
declare i64 @_copy_from_user(ptr, ptr, i64)

define void @allocate_to_field(ptr %object) {
  %new = call ptr @kmalloc(i64 64)
  %field = getelementptr %struct.box, ptr %object, i32 0, i32 0
  store ptr %new, ptr %field
  ret void
}
define void @stack_only() {
  %local = alloca %struct.box
  %field = getelementptr %struct.box, ptr %local, i32 0, i32 1
  store i32 1, ptr %field
  ret void
}
define void @lock_irq_pair(ptr %lock) {
  call void @_raw_spin_lock_irqsave(ptr %lock)
  call void @_raw_spin_unlock_irqrestore(ptr %lock)
  ret void
}
define ptr @tag_and_container(ptr %member) {
  %parent = getelementptr i8, ptr %member, i64 -16
  %address = ptrtoint ptr %parent to i64
  %masked = and i64 %address, -4
  %pointer = inttoptr i64 %masked to ptr
  ret ptr %pointer
}
define i32 @integer_flags(i32 %flags) {
  %masked = and i32 %flags, 7
  ret i32 %masked
}
define void @list_walk(ptr %first) {
entry:
  br label %loop
loop:
  %node = phi ptr [ %first, %entry ], [ %next, %loop ]
  %field = getelementptr %struct.list_head, ptr %node, i32 0, i32 0
  %next = load ptr, ptr %field
  %more = icmp ne ptr %next, null
  br i1 %more, label %loop, label %exit
exit:
  ret void
}
define void @bounded_loop() {
entry:
  br label %loop
loop:
  %i = phi i32 [0, %entry], [%next, %loop]
  %next = add nuw i32 %i, 1
  %more = icmp ult i32 %next, 8
  br i1 %more, label %loop, label %exit
exit:
  ret void
}
define ptr @rcu_load(ptr %object) {
  call void @rcu_read_lock()
  %pointer = load volatile ptr, ptr %object
  call void @rcu_read_unlock()
  ret ptr %pointer
}
define ptr @volatile_without_rcu(ptr %object) {
  %pointer = load volatile ptr, ptr %object
  ret ptr %pointer
}
define i32 @percpu_and_reference(ptr %ref) {
  %cpu = load i32, ptr @cpu_data
  %field = getelementptr %struct.refcount, ptr %ref, i32 0, i32 0
  %old = atomicrmw add ptr %field, i32 1 monotonic
  ret i32 %cpu
}
define void @copy_and_free(ptr %target, ptr %user, ptr %dead) {
  %copied = call i64 @_copy_from_user(ptr %target, ptr %user, i64 8)
  call void @kfree(ptr %dead)
  ret void
}
define i32 @unrelated_nested_member(ptr %object) {
  %field = getelementptr %struct.nested, ptr %object, i32 0, i32 0
  %value = load i32, ptr %field
  ret i32 %value
}
define ptr @actual_nested_list(ptr %object) {
  %field = getelementptr %struct.nested, ptr %object, i32 0, i32 1, i32 0
  %value = load ptr, ptr %field
  ret ptr %value
}
define i32 @actual_nested_reference(ptr %object) {
  %field = getelementptr %struct.nested, ptr %object, i32 0, i32 2, i32 0
  %value = load i32, ptr %field
  ret i32 %value
}
define ptr @deferred_free_is_not_read_side(ptr %object) {
  call void @call_rcu(ptr %object)
  %value = load volatile ptr, ptr %object
  ret ptr %value
}
declare void @call_rcu(ptr)
declare i32 @_raw_spin_trylock_bh(ptr)
declare void @_raw_spin_unlock_bh(ptr)
declare void @_raw_read_lock_irq(ptr)
declare void @_raw_read_unlock_irq(ptr)
declare void @down(ptr)
declare void @up(ptr)
define void @bh_trylock(ptr %lock) {
  %got = call i32 @_raw_spin_trylock_bh(ptr %lock)
  call void @_raw_spin_unlock_bh(ptr %lock)
  ret void
}
define void @rw_irq_pair(ptr %lock) {
  call void @_raw_read_lock_irq(ptr %lock)
  call void @_raw_read_unlock_irq(ptr %lock)
  ret void
}
define void @semaphore_pair(ptr %lock) {
  call void @down(ptr %lock)
  call void @up(ptr %lock)
  ret void
}
define ptr @stored_tag_test_then_subtract(ptr %storage, ptr %fallback) {
  %encoded = load i64, ptr %storage
  %tag = and i64 %encoded, 1
  %untagged = add i64 %encoded, -1
  %fallback_address = ptrtoint ptr %fallback to i64
  %untagged_case = icmp eq i64 %tag, 0
  %chosen = select i1 %untagged_case, i64 %fallback_address, i64 %untagged
  %pointer = inttoptr i64 %chosen to ptr
  ret ptr %pointer
}
define ptr @stored_tag_mask(ptr %storage) {
  %encoded = load i64, ptr %storage
  %address = and i64 %encoded, -4
  %pointer = inttoptr i64 %address to ptr
  ret ptr %pointer
}
define ptr @flags_choose_address(i64 %flags, i64 %first, i64 %second) {
  %masked = and i64 %flags, 1
  %condition = icmp eq i64 %masked, 0
  %address = select i1 %condition, i64 %first, i64 %second
  %pointer = inttoptr i64 %address to ptr
  ret ptr %pointer
}
define i64 @flags_share_address_constant(i64 %flags, i64 %address, ptr %out) {
  %offset = add i64 %address, 1
  %pointer = inttoptr i64 %offset to ptr
  store ptr %pointer, ptr %out
  %masked = and i64 %flags, 1
  ret i64 %masked
}
define ptr @flags_mask_gep_index(ptr %base, i64 %index) {
  %bounded = and i64 %index, 7
  %pointer = getelementptr i8, ptr %base, i64 %bounded
  ret ptr %pointer
}
define void @asm_field_output(ptr %object) {
  %field = getelementptr %struct.box, ptr %object, i32 0, i32 1
  %result = call i32 asm sideeffect "", "=r,=*m,r,*m,~{memory}"(ptr elementtype(i32) %field, i32 1, ptr elementtype(i32) %field)
  ret void
}
define void @asm_field_input_only(ptr %object) {
  %field = getelementptr %struct.box, ptr %object, i32 0, i32 1
  call void asm sideeffect "", "*m,~{memory}"(ptr elementtype(i32) %field)
  ret void
}
define void @asm_stack_output() {
  %object = alloca %struct.box
  %field = getelementptr %struct.box, ptr %object, i32 0, i32 1
  call void asm sideeffect "", "=*m,~{memory}"(ptr elementtype(i32) %field)
  ret void
}
define void @asm_global_output() {
  call void asm sideeffect "", "=*m,~{memory}"(ptr elementtype(i32) @global_counter)
  ret void
}
define void @ordinary_global_output() {
  store i32 1, ptr @global_counter
  ret void
}
define void @asm_register_output_and_memory_clobber(ptr %object) {
  %field = getelementptr %struct.box, ptr %object, i32 0, i32 1
  %result = call i64 asm sideeffect "", "=r,r,~{memory}"(ptr %field)
  ret void
}
declare i1 @file_ref_get(ptr)
declare i1 @__file_ref_put(ptr, i64)
declare i32 @folio_ref_count(ptr)
declare void @page_ref_add(ptr, i32)
declare void @__ns_ref_active_get(ptr)
declare void @__ns_ref_active_put(ptr)
declare i32 @atomic_read(ptr)
define void @file_references(ptr %counter) {
  %acquired = call i1 @file_ref_get(ptr %counter)
  %last = call i1 @__file_ref_put(ptr %counter, i64 0)
  ret void
}
define i32 @page_references(ptr %page) {
  %count = call i32 @folio_ref_count(ptr %page)
  call void @page_ref_add(ptr %page, i32 1)
  ret i32 %count
}
define void @namespace_active_references(ptr %namespace) {
  call void @__ns_ref_active_get(ptr %namespace)
  call void @__ns_ref_active_put(ptr %namespace)
  ret void
}
define i32 @ordinary_atomic_counter(ptr %counter) {
  %count = call i32 @atomic_read(ptr %counter)
  ret i32 %count
}

define i32 @inline_reference_provider(ptr %counter) !dbg !4 {
  %count = load i32, ptr %counter, !dbg !7
  ret i32 %count, !dbg !8
}
define ptr @inline_rcu_provider(ptr %object) !dbg !9 {
  %value = load volatile ptr, ptr %object, !dbg !12
  ret ptr %value, !dbg !13
}
define void @native_inline_imports(ptr %counter, ptr %object) {
  %count = call i32 @inline_reference_provider(ptr %counter)
  %value = call ptr @inline_rcu_provider(ptr %object)
  ret void
}
define i32 @transitive_provider(ptr %counter) {
  %count = call i32 @inline_reference_provider(ptr %counter)
  ret i32 %count
}
define i32 @native_transitive_import(ptr %counter) {
  %count = call i32 @transitive_provider(ptr %counter)
  ret i32 %count
}

define i64 @pointer_condition_selects_flags(ptr %condition_source, i64 %first, i64 %second) {
  %address = ptrtoint ptr %condition_source to i64
  %condition = trunc i64 %address to i1
  %flags = select i1 %condition, i64 %first, i64 %second
  %masked = and i64 %flags, 7
  ret i64 %masked
}
define i64 @selects_pointer_values(ptr %first, ptr %second, i1 %condition) {
  %a = ptrtoint ptr %first to i64
  %b = ptrtoint ptr %second to i64
  %address = select i1 %condition, i64 %a, i64 %b
  %masked = and i64 %address, -4
  ret i64 %masked
}
define void @allocation_condition_selects_existing(ptr %object, ptr %first, ptr %second) {
  %new = call ptr @kmalloc(i64 64)
  %address = ptrtoint ptr %new to i64
  %condition = trunc i64 %address to i1
  %existing = select i1 %condition, ptr %first, ptr %second
  %field = getelementptr %struct.box, ptr %object, i32 0, i32 0
  store ptr %existing, ptr %field
  ret void
}
define void @allocation_index_selects_existing(ptr %object, ptr %array) {
  %new = call ptr @kmalloc(i64 64)
  %index = ptrtoint ptr %new to i64
  %existing = getelementptr i8, ptr %array, i64 %index
  %field = getelementptr %struct.box, ptr %object, i32 0, i32 0
  store ptr %existing, ptr %field
  ret void
}
define void @allocation_value_select_to_field(ptr %object, ptr %existing, i1 %condition) {
  %new = call ptr @kmalloc(i64 64)
  %chosen = select i1 %condition, ptr %new, ptr %existing
  %field = getelementptr %struct.box, ptr %object, i32 0, i32 0
  store ptr %chosen, ptr %field
  ret void
}

!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!3}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "census fixture", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "fixture.c", directory: "/census")
!2 = !DISubroutineType(types: !{})
!3 = !{i32 2, !"Debug Info Version", i32 3}
!4 = distinct !DISubprogram(name: "inline_reference_provider", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!5 = distinct !DISubprogram(name: "file_ref_read", scope: !1, file: !1, line: 10, type: !2, scopeLine: 10, spFlags: DISPFlagDefinition, unit: !0)
!6 = !DILocation(line: 2, scope: !4)
!7 = !DILocation(line: 11, scope: !5, inlinedAt: !6)
!8 = !DILocation(line: 3, scope: !4)
!9 = distinct !DISubprogram(name: "inline_rcu_provider", scope: !1, file: !1, line: 20, type: !2, scopeLine: 20, spFlags: DISPFlagDefinition, unit: !0)
!10 = distinct !DISubprogram(name: "rcu_dereference", scope: !1, file: !1, line: 30, type: !2, scopeLine: 30, spFlags: DISPFlagDefinition, unit: !0)
!11 = !DILocation(line: 21, scope: !9)
!12 = !DILocation(line: 31, scope: !10, inlinedAt: !11)
!13 = !DILocation(line: 22, scope: !9)

; The dependency census must resolve an alias and keep unknown targets open.
@closure_alias = alias i32 (), ptr @closure_leaf
define i32 @closure_leaf() {
  ret i32 7
}
define i32 @closure_alias_caller() {
  %result = call i32 @closure_alias()
  ret i32 %result
}
define i32 @closure_indirect_caller(ptr %target) {
  %result = call i32 %target()
  ret i32 %result
}
