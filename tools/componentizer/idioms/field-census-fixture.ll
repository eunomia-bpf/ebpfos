target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
%folded = type { i32, i32 }
%outer = type { %folded }
@shared = global %folded zeroinitializer
%callback_owner = type {ptr, i64}
@callback_global = global %callback_owner {ptr @callback_first, i64 1}
@callback_array = global [2 x ptr] [ptr @callback_first,ptr @callback_second]
@callback_alias = alias void (i32), ptr @callback_first
@llvm.used = appending global [1 x ptr] [ptr @callback_first], section "llvm.metadata"
@named_metadata = global ptr @callback_second, section "llvm.metadata"
@table_address = global ptr @callback_global

define void @alpha_writer(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  store i32 1, ptr %field
  ret void
}
define void @beta_writer(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  store i32 1, ptr %field
  ret void
}
define void @nested_writer(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  store i32 1, ptr %field
  ret void
}
define void @global_writer() {
  %field = getelementptr %folded, ptr @shared, i64 0, i32 1
  store i32 1, ptr %field
  ret void
}
define void @dynamic_writer(ptr %p, i64 %index) {
  %field = getelementptr %folded, ptr %p, i64 %index, i32 1
  store i32 1, ptr %field
  ret void
}
define void @spanning_writer(ptr %p) { store i64 0, ptr %p ret void }
define void @union_writer(ptr %p) { store i32 0, ptr %p ret void }
define void @bit_writer(ptr %p) { store i32 0, ptr %p ret void }
define void @mismatch_writer(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  store i32 1, ptr %field
  ret void
}
define void @atomic_writer(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %old = atomicrmw add ptr %field, i32 1 monotonic
  ret void
}
define void @stack_only() {
  %p = alloca %folded
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  store i32 1, ptr %field
  %read = load i32, ptr %field
  ret void
}
define i32 @alpha_reader(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @beta_reader(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @nested_reader(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @global_reader() {
  %field = getelementptr %folded, ptr @shared, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @linked_reader(ptr %p) {
  %target = load ptr, ptr %p
  %field = getelementptr %folded, ptr %target, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define void @linked_writer(ptr %p) {
  %target = load ptr, ptr %p
  %field = getelementptr %folded, ptr %target, i64 0, i32 1
  store i32 1, ptr %field
  ret void
}
define i32 @integer_pointer_reader(ptr %p) {
  %bits = load i64, ptr %p
  %target = inttoptr i64 %bits to ptr
  %field = getelementptr %folded, ptr %target, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @union_pointer_reader(ptr %p) {
  %target = load ptr, ptr %p
  %field = getelementptr %folded, ptr %target, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @dynamic_reader(ptr %p, i64 %index) {
  %field = getelementptr %folded, ptr %p, i64 %index, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @bit_reader(ptr %p) {
  %storage = load i32, ptr %p
  %value = and i32 %storage, 1
  ret i32 %value
}
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1)
define void @field_copy(ptr %p, ptr %q) {
  %to = getelementptr %folded, ptr %p, i64 0, i32 1
  %from = getelementptr %folded, ptr %q, i64 0, i32 1
  call void @llvm.memcpy.p0.p0.i64(ptr %to, ptr %from, i64 4, i1 false)
  ret void
}
declare ptr @alpha_factory()
declare ptr @beta_factory()
declare ptr @link_factory(ptr)
declare ptr @void_factory()
declare i64 @integer_factory()
declare ptr @erased_factory(ptr)
declare ptr @unknown_factory()
@factory_alias = alias ptr (), ptr @alpha_factory_body
define ptr @alpha_factory_body() { ret ptr null }

define i32 @alpha_result_reader() {
  %p = call ptr @alpha_factory()
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @alias_result_reader() {
  %p = call ptr @factory_alias()
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define void @beta_result_writer() {
  %p = call ptr @beta_factory()
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  store i32 1, ptr %field
  ret void
}
define i32 @linked_result_reader(ptr %input) {
  %p = call ptr @link_factory(ptr %input)
  %target = load ptr, ptr %p
  %field = getelementptr %folded, ptr %target, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @void_result_reader() {
  %p = call ptr @void_factory()
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @integer_result_reader() {
  %bits = call i64 @integer_factory()
  %p = inttoptr i64 %bits to ptr
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @erased_result_reader(ptr %input) {
  %p = call ptr @erased_factory(ptr %input)
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @unknown_result_reader() {
  %p = call ptr @unknown_factory()
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @indirect_result_reader(ptr %fn) {
  %p = call ptr %fn()
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @mismatched_call_reader() {
  %p = call ptr @alpha_factory(ptr null)
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}

define i32 @select_reader(ptr %p, ptr %q, i32 %which) {
  %condition = icmp ne i32 %which, 0
  %chosen = select i1 %condition, ptr %p, ptr %q
  %field = getelementptr %folded, ptr %chosen, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define void @phi_writer(ptr %p, ptr %q, i32 %which) {
  %condition = icmp ne i32 %which, 0
  br i1 %condition, label %a, label %b
 a: br label %merge
 b: br label %merge
 merge:
  %chosen = phi ptr [ %p, %a ], [ %q, %b ]
  %field = getelementptr %folded, ptr %chosen, i64 0, i32 1
  store i32 1, ptr %field
  ret void
}
define i32 @folded_merge_reader(ptr %p, ptr %q, i32 %which) {
  %condition = icmp ne i32 %which, 0
  %chosen = select i1 %condition, ptr %p, ptr %q
  %field = getelementptr %folded, ptr %chosen, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @offset_merge_reader(ptr %p, ptr %q, i32 %which) {
  %condition = icmp ne i32 %which, 0
  %interior = getelementptr %folded, ptr %q, i64 1
  %chosen = select i1 %condition, ptr %p, ptr %interior
  %field = getelementptr %folded, ptr %chosen, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @cyclic_merge_reader(ptr %p, i32 %iterations) {
  br label %loop
 loop:
  %chosen = phi ptr [ %p, %0 ], [ %next, %loop ]
  %next = getelementptr %folded, ptr %chosen, i64 0
  %condition = icmp ne i32 %iterations, 0
  br i1 %condition, label %loop, label %done
 done:
  %field = getelementptr %folded, ptr %chosen, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @null_merge_reader(ptr %p, i32 %which) {
  %condition = icmp ne i32 %which, 0
  %chosen = select i1 %condition, ptr %p, ptr null
  %field = getelementptr %folded, ptr %chosen, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @mixed_local_reader(ptr %p, i32 %which) {
  %local = alloca %folded
  %condition = icmp ne i32 %which, 0
  %chosen = select i1 %condition, ptr %p, ptr %local
  %field = getelementptr %folded, ptr %chosen, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}
define i32 @merged_link_reader(ptr %p, ptr %q, i32 %which) {
  %condition = icmp ne i32 %which, 0
  %chosen = select i1 %condition, ptr %p, ptr %q
  %target = load ptr, ptr %chosen
  %field = getelementptr %folded, ptr %target, i64 0, i32 1
  %value = load i32, ptr %field
  ret i32 %value
}

declare void @consume_address(ptr)
define ptr @alpha_address(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  ret ptr %field
}
define ptr @beta_address(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  ret ptr %field
}
define ptr @nested_address(ptr %p) {
  %field = getelementptr %outer, ptr %p, i64 0, i32 0, i32 1
  ret ptr %field
}
define void @pass_address(ptr %p) {
  %field = getelementptr %folded, ptr %p, i64 0, i32 1
  call void @consume_address(ptr %field)
  ret void
}
define void @store_address(ptr %p, ptr %q) {
  store ptr %q, ptr %p
  ret void
}
define ptr @negative_address(ptr %p) {
  %field = getelementptr i8, ptr %p, i64 -1
  ret ptr %field
}
define ptr @integer_address(i64 %p) {
  %base = inttoptr i64 %p to ptr
  %field = getelementptr i8, ptr %base, i64 4
  ret ptr %field
}

define void @callback_first(i32 %value) { ret void }
define void @callback_second(i32 %value) { ret void }
define void @callback_store(ptr %p) {
  store ptr @callback_alias, ptr %p
  ret void
}
define void @callback_select(ptr %p, i32 %choice) {
  %condition = icmp ne i32 %choice, 0
  %target = select i1 %condition, ptr @callback_first, ptr @callback_second
  store ptr %target,ptr %p
  ret void
}
define void @callback_unknown(ptr %p,ptr %callback) {
  store ptr %callback,ptr %p
  ret void
}
define void @callback_mixed(ptr %p,ptr %callback,i32 %choice) {
  %condition = icmp ne i32 %choice,0
  %target = select i1 %condition,ptr @callback_first,ptr %callback
  store ptr %target,ptr %p
  ret void
}
define void @callback_clear(ptr %p) {
  store ptr null,ptr %p
  ret void
}
define void @callback_atomic(ptr %p) {
  %old = atomicrmw xchg ptr %p,ptr @callback_second monotonic
  ret void
}
define void @callback_integer(ptr %p) {
  %bits = ptrtoint ptr @callback_first to i64
  %slot = getelementptr %callback_owner,ptr %p,i64 0,i32 1
  store i64 %bits,ptr %slot
  ret void
}
define ptr @callback_return() { ret ptr @callback_first }
declare void @callback_register(ptr)
define void @callback_pass() {
  call void @callback_register(ptr @callback_first)
  ret void
}
define void @callback_cycle(ptr %p,i32 %choice) {
  br label %loop
loop:
  %target = phi ptr [@callback_first,%0],[%target,%loop]
  %condition = icmp ne i32 %choice,0
  store ptr %target,ptr %p
  br i1 %condition,label %loop,label %exit
exit:
  ret void
}
declare void @llvm.memmove.p0.p0.i64(ptr, ptr, i64, i1)
define void @callback_copy(ptr %p) {
  call void @llvm.memcpy.p0.p0.i64(ptr %p,ptr @callback_global,i64 16,i1 false)
  ret void
}
define void @callback_copy_slice(ptr %p) {
  %source = getelementptr [2 x ptr],ptr @callback_array,i64 0,i64 1
  call void @llvm.memcpy.p0.p0.i64(ptr %p,ptr %source,i64 8,i1 false)
  ret void
}
define void @callback_copy_partial(ptr %p) {
  %source = getelementptr i8,ptr @callback_global,i64 2
  %target = getelementptr i8,ptr %p,i64 2
  call void @llvm.memcpy.p0.p0.i64(ptr %target,ptr %source,i64 4,i1 false)
  ret void
}
define void @callback_copy_dynamic(ptr %p,i64 %bytes) {
  call void @llvm.memcpy.p0.p0.i64(ptr %p,ptr @callback_global,i64 %bytes,i1 false)
  ret void
}
define void @callback_copy_unknown(ptr %p,ptr %q) {
  call void @llvm.memcpy.p0.p0.i64(ptr %p,ptr %q,i64 8,i1 false)
  ret void
}
define void @callback_copy_move(ptr %p) {
  call void @llvm.memmove.p0.p0.i64(ptr %p,ptr @callback_global,i64 8,i1 true)
  ret void
}
define void @callback_copy_zero(ptr %p) {
  call void @llvm.memcpy.p0.p0.i64(ptr %p,ptr @callback_global,i64 0,i1 false)
  ret void
}
define void @callback_copy_metadata(ptr %p) {
  call void @llvm.memcpy.p0.p0.i64(ptr %p,ptr @named_metadata,i64 8,i1 false)
  ret void
}
