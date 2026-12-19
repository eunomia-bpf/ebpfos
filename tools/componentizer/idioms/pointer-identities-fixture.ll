; SPDX-License-Identifier: GPL-2.0-only
target datalayout = "e-m:e-p:64:64-p1:64:64-p2:64:64:64:32-i64:64-n8:16:32:64-S128-ni:1"
target triple = "x86_64-unknown-linux-gnu"
; Only the taken edge may read the field, including the critical entry edge.
; CHECK-LABEL: define i32 @joined_read(
; CHECK: br i1 %pick, label %[[A:[^,]+]], label %other
; CHECK: [[A]]:
; CHECK: getelementptr i8, ptr %a, i64 8
; CHECK-NEXT: {{.*}}load i32
; CHECK: br i1 %skip, label %exit, label %[[B:[^ ]+]]
; CHECK: [[B]]:
; CHECK: getelementptr i8, ptr %b, i64 8
; CHECK-NEXT: {{.*}}load i32
; CHECK: phi i32
; CHECK-NEXT: ret i32
; CHECK: exit:
; CHECK-NEXT: ret i32 0
define i32 @joined_read(ptr %a, ptr %b, i1 %pick, i1 %skip) {
entry:
  br i1 %pick, label %join, label %other
other:
  br i1 %skip, label %exit, label %join
join:
  %base = phi ptr [ %a, %entry ], [ %b, %other ]
  %field = getelementptr i8, ptr %base, i64 8
  %value = load i32, ptr %field
  ret i32 %value
exit:
  ret i32 0
}
; CHECK-LABEL: define void @joined_write(
; CHECK: store i32 7, ptr %a
; CHECK: store i32 7, ptr %b
; CHECK-NOT: store
; CHECK: ret void
define void @joined_write(ptr %a, ptr %b, i1 %pick) {
entry:
  br i1 %pick, label %join, label %other
other:
  br label %join
join:
  %base = phi ptr [ %a, %entry ], [ %b, %other ]
  store i32 7, ptr %base
  ret void
}
; CHECK-LABEL: define i32 @ordered_read(
; CHECK: %base = phi ptr
; CHECK-NEXT: %value = load volatile i32, ptr %base
define i32 @ordered_read(ptr %a, ptr %b, i1 %pick) {
entry:
  br i1 %pick, label %join, label %other
other:
  br label %join
join:
  %base = phi ptr [ %a, %entry ], [ %b, %other ]
  %value = load volatile i32, ptr %base
  ret i32 %value
}
; CHECK-LABEL: define i32 @computed_read(
; CHECK: getelementptr i8, ptr %a, i64 4
; CHECK-NEXT: {{.*}}load i32
; CHECK: getelementptr i8, ptr %b, i64 4
; CHECK-NEXT: {{.*}}load i32
; CHECK: join:
; CHECK-NEXT: %[[VALUE:[^ ]+]] = phi i32
; CHECK-NEXT: %low = trunc i64 %x to i32
; CHECK-NEXT: %sum = add i32 %low, 1
; CHECK-NEXT: %result = xor i32 %[[VALUE]], %sum
define i32 @computed_read(ptr %a, ptr %b, i1 %pick, i64 %x) {
entry:
  br i1 %pick, label %join, label %other
other:
  br label %join
join:
  %base = phi ptr [ %a, %entry ], [ %b, %other ]
  %low = trunc i64 %x to i32
  %field = getelementptr i8, ptr %base, i64 4
  %sum = add i32 %low, 1
  %value = load i32, ptr %field
  %result = xor i32 %value, %sum
  ret i32 %result
}
; CHECK-LABEL: define i32 @aliasing_write(
; CHECK: %base = phi ptr
; CHECK-NEXT: store i32 7, ptr %dest
; CHECK-NEXT: %value = load i32, ptr %base
define i32 @aliasing_write(ptr %a, ptr %b, ptr %dest, i1 %pick) {
entry:
  br i1 %pick, label %join, label %other
other:
  br label %join
join:
  %base = phi ptr [ %a, %entry ], [ %b, %other ]
  store i32 7, ptr %dest
  %value = load i32, ptr %base
  ret i32 %value
}
; CHECK-LABEL: define void @walk(
; CHECK: %[[FIRST:[^ ]+]] = load ptr, ptr %head
; CHECK-NEXT: br label %loop
; CHECK: loop:
; CHECK-NEXT: %[[NEXT:[^ ]+]] = phi ptr [ %[[FIRST]], %entry ], [ %[[MORE:[^ ]+]], %[[LATCH:[^ ]+]] ]
; CHECK-NEXT: %done = icmp eq ptr %[[NEXT]], null
; CHECK-NEXT: br i1 %done, label %exit, label %[[LATCH]]
; CHECK: [[LATCH]]:
; CHECK-NEXT: %[[MORE]] = load ptr, ptr %[[NEXT]]
; CHECK-NEXT: br label %loop
; CHECK: exit:
; CHECK-NEXT: ret void
define void @walk(ptr %head) {
entry:
  br label %loop
loop:
  %node = phi ptr [ %head, %entry ], [ %next, %loop ]
  %next = load ptr, ptr %node
  %done = icmp eq ptr %next, null
  br i1 %done, label %exit, label %loop
exit:
  ret void
}
; CHECK-LABEL: define void @selected_write(
; CHECK: freeze i1 %pick
; CHECK: br i1
; CHECK: store i32 9, ptr %a
; CHECK: store i32 9, ptr %b
; CHECK-NOT: select i1
; CHECK: ret void
define void @selected_write(ptr %a, ptr %b, i1 %pick) {
  %base = select i1 %pick, ptr %a, ptr %b
  store i32 9, ptr %base
  ret void
}
; CHECK-LABEL: define ptr @shared_choice(
; CHECK: %base = select i1
; CHECK: store i32 9, ptr %base
; CHECK: ret ptr %base
define ptr @shared_choice(ptr %a, ptr %b, i1 %pick) {
  %base = select i1 %pick, ptr %a, ptr %b
  store i32 9, ptr %base
  ret ptr %base
}
define ptr @reverse_cursor(ptr %base, i64 %steps, i8 %byte) {
entry:
  %empty = icmp eq i64 %steps, 0
  br i1 %empty, label %empty_return, label %prepare
empty_return:
  ret ptr %base
prepare:
  %initial = getelementptr i8, ptr %base, i64 %steps
  br label %loop
loop:
  %pointer = phi ptr [ %initial, %prepare ], [ %previous, %loop ]
  %count = phi i64 [ %steps, %prepare ], [ %less, %loop ]
  %previous = getelementptr i8, ptr %pointer, i64 -1
  %less = add i64 %count, -1
  %more = icmp ugt i64 %count, 1
  br i1 %more, label %loop, label %exit
exit:
  %negative = sub i64 0, %less
  %restore = getelementptr i8, ptr %previous, i64 %negative
  store i8 %byte, ptr %restore, align 1
  ret ptr %restore
}
define ptr @unknown_offset(ptr %base, i64 %offset) {
  %p = getelementptr i8, ptr %base, i64 %offset
  ret ptr %p
}
define ptr @different_origin(ptr %a, ptr %b) {
  %x = ptrtoint ptr %a to i64
  %y = ptrtoint ptr %b to i64
  %offset = sub i64 %y, %x
  %p = getelementptr i8, ptr %a, i64 %offset
  ret ptr %p
}
define ptr addrspace(1) @nonintegral(ptr addrspace(1) %base) {
  %p = getelementptr i8, ptr addrspace(1) %base, i64 0
  ret ptr addrspace(1) %p
}
define ptr addrspace(2) @short_index(ptr addrspace(2) %base) {
  %p = getelementptr i8, ptr addrspace(2) %base, i64 0
  ret ptr addrspace(2) %p
}
