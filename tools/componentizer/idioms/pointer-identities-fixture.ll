; SPDX-License-Identifier: GPL-2.0-only
target datalayout = "e-m:e-p:64:64-p1:64:64-p2:64:64:64:32-i64:64-n8:16:32:64-S128-ni:1"
target triple = "x86_64-unknown-linux-gnu"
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
