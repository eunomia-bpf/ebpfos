; SPDX-License-Identifier: GPL-2.0-only
target datalayout = "e-m:e-p:64:64-p1:64:64-p2:64:64:64:32-i64:64-n8:16:32:64-S128-ni:1"
target triple = "x86_64-unknown-linux-gnu"
define void @backward(ptr %base, i64 %length, i8 %byte) {
entry:
  %enough = icmp uge i64 %length, 4
  br i1 %enough, label %prepare, label %exit
prepare:
  %initial = getelementptr i8, ptr %base, i64 %length
  %remaining = add i64 %length, -4
  br label %loop
loop:
  %pointer = phi ptr [ %initial, %prepare ], [ %previous, %loop ]
  %count = phi i64 [ %remaining, %prepare ], [ %less, %loop ]
  %previous = getelementptr i8, ptr %pointer, i64 -4
  store i8 %byte, ptr %previous, align 1
  %less = add i64 %count, -4
  %more = icmp uge i64 %count, 4
  br i1 %more, label %loop, label %exit
exit:
  ret void
}
define void @forward(ptr %base, i64 %length, i8 %byte) {
entry:
  %empty = icmp eq i64 %length, 0
  br i1 %empty, label %exit, label %loop
loop:
  %pointer = phi ptr [ %base, %entry ], [ %next, %loop ]
  %count = phi i64 [ 0, %entry ], [ %more, %loop ]
  store i8 %byte, ptr %pointer, align 1
  %next = getelementptr i8, ptr %pointer, i64 1
  %more = add i64 %count, 1
  %done = icmp eq i64 %more, %length
  br i1 %done, label %exit, label %loop
exit:
  ret void
}
define ptr @different_step(ptr %base, i64 %length) {
entry:
  br label %loop
loop:
  %pointer = phi ptr [ %base, %entry ], [ %next, %loop ]
  %count = phi i64 [ 0, %entry ], [ %more, %loop ]
  %next = getelementptr i8, ptr %pointer, i64 2
  %more = add i64 %count, 1
  %done = icmp eq i64 %more, %length
  br i1 %done, label %exit, label %loop
exit:
  ret ptr %next
}
define ptr @different_origin(ptr %base, ptr %other, i1 %choose, i64 %length) {
entry:
  br label %loop
loop:
  %pointer = phi ptr [ %base, %entry ], [ %chosen, %loop ]
  %count = phi i64 [ 0, %entry ], [ %more, %loop ]
  %next = getelementptr i8, ptr %pointer, i64 1
  %chosen = select i1 %choose, ptr %next, ptr %other
  %more = add i64 %count, 1
  %done = icmp eq i64 %more, %length
  br i1 %done, label %exit, label %loop
exit:
  ret ptr %chosen
}
define ptr addrspace(1) @nonintegral(ptr addrspace(1) %base, i64 %length) {
entry:
  br label %loop
loop:
  %pointer = phi ptr addrspace(1) [ %base, %entry ], [ %next, %loop ]
  %count = phi i64 [ 0, %entry ], [ %more, %loop ]
  %next = getelementptr i8, ptr addrspace(1) %pointer, i64 1
  %more = add i64 %count, 1
  %done = icmp eq i64 %more, %length
  br i1 %done, label %exit, label %loop
exit:
  ret ptr addrspace(1) %next
}
define ptr addrspace(2) @short_index(ptr addrspace(2) %base, i64 %length) {
entry:
  br label %loop
loop:
  %pointer = phi ptr addrspace(2) [ %base, %entry ], [ %next, %loop ]
  %count = phi i64 [ 0, %entry ], [ %more, %loop ]
  %next = getelementptr i8, ptr addrspace(2) %pointer, i64 1
  %more = add i64 %count, 1
  %done = icmp eq i64 %more, %length
  br i1 %done, label %exit, label %loop
exit:
  ret ptr addrspace(2) %next
}
