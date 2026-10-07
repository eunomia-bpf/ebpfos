; Measurement fixtures; this pass must leave normalized IR unchanged.
target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
@fixed = internal constant { ptr, ptr } { ptr @a, ptr @b }
@mutable = internal global ptr @a
@weak = weak constant ptr @a
@initialized = externally_initialized constant ptr @a
@null = internal constant ptr null
@bad_signature = internal constant ptr @wrong
@alias = internal alias void (), ptr @a
define internal void @a() { ret void }
define internal void @b() { ret void }
define internal void @wrong(i32 %n) { ret void }
define void @select_known(i1 %choice) {
  %target = select i1 %choice, ptr @a, ptr @b
  call void %target()
  ret void
}
define void @phi_known(i1 %choice) {
  br i1 %choice, label %left, label %right
left:
  br label %join
right:
  br label %join
join:
  %target = phi ptr [ @a, %left ], [ @b, %right ]
  call void %target()
  ret void
}
define void @load_fixed() {
  %slot = getelementptr { ptr, ptr }, ptr @fixed, i64 0, i32 1
  %target = load ptr, ptr %slot
  call void %target()
  ret void
}
define void @load_mutable() {
  %target = load ptr, ptr @mutable
  call void %target()
  ret void
}
define void @load_weak() {
  %target = load ptr, ptr @weak
  call void %target()
  ret void
}
define void @load_initialized() {
  %target = load ptr, ptr @initialized
  call void %target()
  ret void
}
define void @load_volatile() {
  %target = load volatile ptr, ptr @fixed
  call void %target()
  ret void
}
define void @load_atomic() {
  %target = load atomic ptr, ptr @fixed monotonic, align 8
  call void %target()
  ret void
}
define void @load_null() {
  %target = load ptr, ptr @null
  call void %target()
  ret void
}
define void @load_bad_signature() {
  %target = load ptr, ptr @bad_signature
  call void %target()
  ret void
}
define void @select_partial(i1 %choice, ptr %unknown) {
  %target = select i1 %choice, ptr @a, ptr %unknown
  call void %target()
  ret void
}
define void @select_poison(i1 %choice) {
  %target = select i1 %choice, ptr @a, ptr poison
  call void %target()
  ret void
}
define void @phi_cycle(i1 %again) {
  br label %loop
loop:
  %target = phi ptr [ @a, %0 ], [ %target, %loop ]
  call void %target()
  br i1 %again, label %loop, label %exit
exit:
  ret void
}
define void @select_alias(i1 %choice) {
  %target = select i1 %choice, ptr @alias, ptr @b
  call void %target()
  ret void
}
define void @dynamic_slot(i64 %index) {
  %slot = getelementptr { ptr, ptr }, ptr @fixed, i64 %index, i32 0
  %target = load ptr, ptr %slot
  call void %target()
  ret void
}
