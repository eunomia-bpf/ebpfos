target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
%folded = type { i32, i32 }
@shared = global %folded zeroinitializer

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
