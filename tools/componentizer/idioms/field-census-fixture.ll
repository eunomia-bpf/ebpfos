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
  ret void
}
