; Compiler diagnostics only; never substituted for kernel source.
target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
@objects = internal global [4 x i64] zeroinitializer, align 8
@other = internal global i64 999
@base = internal global ptr null
@offsets = internal global [4 x i64] zeroinitializer
@volatile_slot = internal global ptr null
@escaped_slot = internal global ptr null
@escape = global ptr @escaped_slot
@missing_slot = internal global ptr @objects
@conflict_slot = internal global ptr null
@alias_slot = internal global ptr null
@nonaffine = internal global [4 x i64] zeroinitializer
@unbounded = internal global [4 x i64] zeroinitializer
@partial = internal global [4 x i64] zeroinitializer
@self_slot = internal global ptr null
@signed_offsets = internal global [2 x i64] zeroinitializer
@update_objects = internal global [4 x i64] zeroinitializer
@update_base = internal global ptr null
@update_offsets = internal global [4 x i64] zeroinitializer
@unknown_base = internal global ptr null
@atomic_base = internal global ptr null
@wide_write_base = internal global ptr null
@mixed_base = internal global ptr null
@mixed_offsets = internal global [2 x i32] zeroinitializer

define internal i64 @mixed_writer(i32 %cpu, i1 %write) noinline {
  %p = load ptr, ptr @mixed_base
  %word = ptrtoint ptr %p to i64
  %i = zext i32 %cpu to i64
  %slot = getelementptr [2 x i32], ptr @mixed_offsets, i64 0, i64 %i
  %offset = load i64, ptr %slot, align 4
  %address = add i64 %word, %offset
  %actual = inttoptr i64 %address to ptr
  br i1 %write, label %effect, label %done
effect:
  store volatile i64 7, ptr %actual
  br label %done
done:
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @mixed_write_control() {
  store ptr @objects, ptr @mixed_base
  store i32 0, ptr @mixed_offsets
  store i32 1, ptr getelementptr ([2 x i32], ptr @mixed_offsets, i64 0, i64 1)
  %r = call i64 @mixed_writer(i32 0, i1 false)
  ret i64 %r
}

define internal i64 @wide_writer(i64 %offset, i64 %value) noinline {
  %p = load ptr, ptr @wide_write_base
  %word = ptrtoint ptr %p to i64
  %address = add i64 %word, %offset
  %actual = inttoptr i64 %address to ptr
  store volatile i64 %value, ptr %actual
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @wide_write_control(i64 %offset, i64 %value) {
  store ptr @objects, ptr @wide_write_base
  %r = call i64 @wide_writer(i64 %offset, i64 %value)
  ret i64 %r
}

define internal void @updater(i32 %cpu, i64 %value) noinline {
  %p = load ptr, ptr @update_base
  %word = ptrtoint ptr %p to i64
  %index = zext i32 %cpu to i64
  %slot = getelementptr [4 x i64], ptr @update_offsets, i64 0, i64 %index
  %offset = load i64, ptr %slot
  %address = add i64 %word, %offset
  %actual = inttoptr i64 %address to ptr
  store volatile i64 %value, ptr %actual
  ret void
}
define internal i64 @update_reader(i32 %cpu) noinline {
  %p = load ptr, ptr @update_base
  %word = ptrtoint ptr %p to i64
  %index = zext i32 %cpu to i64
  %slot = getelementptr [4 x i64], ptr @update_offsets, i64 0, i64 %index
  %offset = load i64, ptr %slot
  %address = add i64 %word, %offset
  %actual = inttoptr i64 %address to ptr
  %r = load volatile i64, ptr %actual
  ret i64 %r
}
define i64 @update_good(i64 %value, i32 %input) {
  store i64 0, ptr @update_offsets
  store i64 8, ptr getelementptr ([4 x i64], ptr @update_offsets, i64 0, i64 1)
  store i64 16, ptr getelementptr ([4 x i64], ptr @update_offsets, i64 0, i64 2)
  store i64 24, ptr getelementptr ([4 x i64], ptr @update_offsets, i64 0, i64 3)
  store ptr @update_objects, ptr @update_base
  %cpu = and i32 %input, 3
  call void @updater(i32 %cpu, i64 %value)
  %r = call i64 @update_reader(i32 %cpu)
  ret i64 %r
}
define internal i64 @unknown_writer(ptr %unknown, i64 %value) noinline {
  %p = load ptr, ptr @unknown_base
  store i64 %value, ptr %unknown
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @unknown_write_control(ptr %unknown, i64 %value) {
  store ptr @objects, ptr @unknown_base
  %r = call i64 @unknown_writer(ptr %unknown, i64 %value)
  ret i64 %r
}
define internal i64 @atomic_writer(i64 %value) noinline {
  %p = load ptr, ptr @atomic_base
  store atomic i64 %value, ptr %p monotonic, align 8
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @atomic_write_control(i64 %value) {
  store ptr @objects, ptr @atomic_base
  %r = call i64 @atomic_writer(i64 %value)
  ret i64 %r
}

define internal i64 @signed_reader(i1 %cpu) noinline {
  %p = getelementptr [2 x i64], ptr @signed_offsets, i64 0, i1 %cpu
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @signed_control(i1 %cpu) {
  store i64 0, ptr @signed_offsets
  store i64 8, ptr getelementptr ([2 x i64], ptr @signed_offsets, i64 0, i64 1)
  %r = call i64 @signed_reader(i1 %cpu)
  ret i64 %r
}

define internal i64 @self_reader() noinline {
  %p = load ptr, ptr @self_slot
  %q = load ptr, ptr %p
  %a = ptrtoint ptr %p to i64
  %b = ptrtoint ptr %q to i64
  %r = sub i64 %b, %a
  ret i64 %r
}
define i64 @self_control() {
  store ptr @self_slot, ptr @self_slot
  %r = call i64 @self_reader()
  ret i64 %r
}
define void @self_alias_writer(ptr %value) {
  %p = load ptr, ptr @self_slot
  store ptr %value, ptr %p
  ret void
}

define internal i64 @reader(i32 %cpu) noinline {
  %p = load ptr, ptr @base
  %word = ptrtoint ptr %p to i64
  %index = zext i32 %cpu to i64
  %slot = getelementptr [4 x i64], ptr @offsets, i64 0, i64 %index
  %offset = load i64, ptr %slot
  %address = add i64 %word, %offset
  %actual = inttoptr i64 %address to ptr
  %r = load volatile i64, ptr %actual
  ret i64 %r
}
define i64 @good(i64 %value, i32 %input) {
  store i64 %value, ptr @objects
  %v1 = add i64 %value, 1
  %v2 = add i64 %value, 2
  %v3 = add i64 %value, 3
  store i64 %v1, ptr getelementptr ([4 x i64], ptr @objects, i64 0, i64 1)
  store i64 %v2, ptr getelementptr ([4 x i64], ptr @objects, i64 0, i64 2)
  store i64 %v3, ptr getelementptr ([4 x i64], ptr @objects, i64 0, i64 3)
  store i64 0, ptr @offsets
  store i64 8, ptr getelementptr ([4 x i64], ptr @offsets, i64 0, i64 1)
  store i64 16, ptr getelementptr ([4 x i64], ptr @offsets, i64 0, i64 2)
  store i64 24, ptr getelementptr ([4 x i64], ptr @offsets, i64 0, i64 3)
  store ptr @objects, ptr @base
  %cpu = and i32 %input, 3
  %r = call i64 @reader(i32 %cpu)
  ret i64 %r
}
define internal i64 @volatile_reader() noinline {
  %p = load volatile ptr, ptr @volatile_slot
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @volatile_control() {
  store ptr @objects, ptr @volatile_slot
  %r = call i64 @volatile_reader()
  ret i64 %r
}
define internal i64 @escape_reader() noinline {
  %p = load ptr, ptr @escaped_slot
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @escape_control() {
  store ptr @objects, ptr @escaped_slot
  %r = call i64 @escape_reader()
  ret i64 %r
}
define internal i64 @missing_reader() noinline {
  %p = load ptr, ptr @missing_slot
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @missing_control() {
  %r = call i64 @missing_reader()
  ret i64 %r
}
define i64 @initialized_control() {
  store ptr @objects, ptr @missing_slot
  %r = call i64 @missing_reader()
  ret i64 %r
}
define internal i64 @conflict_reader() noinline {
  %p = load ptr, ptr @conflict_slot
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @conflict_first() {
  store ptr @objects, ptr @conflict_slot
  %r = call i64 @conflict_reader()
  ret i64 %r
}
define i64 @conflict_second() {
  store ptr @other, ptr @conflict_slot
  %r = call i64 @conflict_reader()
  ret i64 %r
}
define internal i64 @alias_reader() noinline {
  %p = load ptr, ptr @alias_slot
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @alias_control(ptr %unknown) {
  store ptr @objects, ptr @alias_slot
  store i64 31, ptr %unknown
  %r = call i64 @alias_reader()
  ret i64 %r
}
define internal i64 @nonaffine_reader(i32 %cpu) noinline {
  %i = zext i32 %cpu to i64
  %p = getelementptr [4 x i64], ptr @nonaffine, i64 0, i64 %i
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @nonaffine_control(i32 %input) {
  store i64 0, ptr @nonaffine
  store i64 8, ptr getelementptr ([4 x i64], ptr @nonaffine, i64 0, i64 1)
  store i64 19, ptr getelementptr ([4 x i64], ptr @nonaffine, i64 0, i64 2)
  store i64 24, ptr getelementptr ([4 x i64], ptr @nonaffine, i64 0, i64 3)
  %cpu = and i32 %input, 3
  %r = call i64 @nonaffine_reader(i32 %cpu)
  ret i64 %r
}
define internal i64 @unbounded_reader(i32 %cpu) noinline {
  %i = sext i32 %cpu to i64
  %p = getelementptr [4 x i64], ptr @unbounded, i64 0, i64 %i
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @unbounded_control(i32 %input) {
  store i64 0, ptr @unbounded
  store i64 8, ptr getelementptr ([4 x i64], ptr @unbounded, i64 0, i64 1)
  store i64 16, ptr getelementptr ([4 x i64], ptr @unbounded, i64 0, i64 2)
  store i64 24, ptr getelementptr ([4 x i64], ptr @unbounded, i64 0, i64 3)
  %r = call i64 @unbounded_reader(i32 %input)
  ret i64 %r
}
define internal i64 @partial_reader(i32 %cpu) noinline {
  %i = zext i32 %cpu to i64
  %p = getelementptr [4 x i64], ptr @partial, i64 0, i64 %i
  %r = load i64, ptr %p
  ret i64 %r
}
define i64 @partial_control(i32 %input) {
  store i64 8, ptr getelementptr ([4 x i64], ptr @partial, i64 0, i64 1)
  %cpu = and i32 %input, 3
  %r = call i64 @partial_reader(i32 %cpu)
  ret i64 %r
}
