; Compiler unit fixtures, not kernel algorithm replacements.
target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
target triple = "x86_64-unknown-linux-gnu"
%record = type { i8, [5 x i16] }

define i64 @byte_offset(ptr align 16 %base, i32 %index) {
  %p = getelementptr i8, ptr %base, i32 %index
  %v = ptrtoint ptr %p to i64
  %bits = and i64 %v, 15
  ret i64 %bits
}
define i64 @typed_offset(ptr align 16 %base, i32 %index) {
  %p = getelementptr %record, ptr %base, i64 0, i32 1, i32 %index
  %v = ptrtoint ptr %p to i64
  %bits = and i64 7, %v
  ret i64 %bits
}
define i64 @unknown_alignment(ptr %base, i32 %index) {
  %p = getelementptr i8, ptr %base, i32 %index
  %v = ptrtoint ptr %p to i64
  %bits = and i64 %v, 15
  ret i64 %bits
}
define i64 @non_tag_mask(ptr align 16 %base, i32 %index) {
  %p = getelementptr i8, ptr %base, i32 %index
  %v = ptrtoint ptr %p to i64
  %bits = and i64 %v, 5
  ret i64 %bits
}
define i64 @insufficient_alignment(ptr align 8 %base, i32 %index) {
  %p = getelementptr i8, ptr %base, i32 %index
  %v = ptrtoint ptr %p to i64
  %bits = and i64 %v, 15
  ret i64 %bits
}
define i64 @loaded_encoding(ptr %slot) {
  %p = load ptr, ptr %slot
  %v = ptrtoint ptr %p to i64
  %bits = and i64 %v, 3
  ret i64 %bits
}
define ptr @encode(ptr align 16 %base, i64 %tag) {
  %v = ptrtoint ptr %base to i64
  %low = and i64 %tag, 15
  %bits = or i64 %v, %low
  %p = inttoptr i64 %bits to ptr
  ret ptr %p
}
define ptr @unknown_encoder_alignment(ptr %base, i64 %tag) {
  %v = ptrtoint ptr %base to i64
  %low = and i64 %tag, 15
  %bits = or i64 %v, %low
  %p = inttoptr i64 %bits to ptr
  ret ptr %p
}
define ptr @unbounded_encoder_tag(ptr align 16 %base, i64 %tag) {
  %v = ptrtoint ptr %base to i64
  %bits = or i64 %v, %tag
  %p = inttoptr i64 %bits to ptr
  ret ptr %p
}

define i64 @integer_or(ptr align 16 %base, i64 %tag, ptr %slot) {
  %v = ptrtoint ptr %base to i64
  %low = and i64 %tag, 15
  %bits = or i64 %v, %low
  store volatile i64 %bits, ptr %slot, align 8
  ret i64 %bits
}
define i64 @integer_add(ptr align 16 %base, i64 %tag) {
  %v = ptrtoint ptr %base to i64
  %low = and i64 %tag, 15
  %bits = add i64 %low, %v
  ret i64 %bits
}
define i64 @integer_unknown_alignment(ptr %base, i64 %tag) {
  %v = ptrtoint ptr %base to i64
  %low = and i64 %tag, 15
  %bits = or i64 %v, %low
  ret i64 %bits
}
define i64 @integer_unbounded_tag(ptr align 16 %base, i64 %tag) {
  %v = ptrtoint ptr %base to i64
  %bits = add i64 %v, %tag
  ret i64 %bits
}
