; SPDX-License-Identifier: GPL-2.0-only
target datalayout = "e-m:e-p:64:64-p1:64:64-p2:64:64:64:32-i64:64-n8:16:32:64-S128-ni:1"
target triple = "x86_64-unknown-linux-gnu"
define i64 @walk(ptr %base, i64 %start, i64 %step, i64 %count) {
entry:
  %address = ptrtoint ptr %base to i64
  %first = add i64 %start, %address
  %empty = icmp eq i64 %count, 0
  br i1 %empty, label %done, label %loop
loop:
  %p = phi i64 [ %first, %entry ], [ %next, %loop ]
  %n = phi i64 [ %count, %entry ], [ %less, %loop ]
  %sum = phi i64 [ 0, %entry ], [ %total, %loop ]
  %pointer = inttoptr i64 %p to ptr
  %byte = load i8, ptr %pointer, align 1
  %word = zext i8 %byte to i64
  %total = add i64 %sum, %word
  %next = add i64 %p, %step
  %less = sub i64 %n, 1
  %stop = icmp eq i64 %less, 0
  br i1 %stop, label %done, label %loop
done:
  %result = phi i64 [ 0, %entry ], [ %total, %loop ]
  ret i64 %result
}
@global_bytes = global [512 x i8] zeroinitializer, align 8
define i64 @global_walk(i64 %start, i64 %step, i64 %count) {
entry:
  %first = add i64 %start, ptrtoint (ptr @global_bytes to i64)
  %empty = icmp eq i64 %count, 0
  br i1 %empty, label %done, label %loop
loop:
  %p = phi i64 [ %first, %entry ], [ %next, %loop ]
  %n = phi i64 [ %count, %entry ], [ %less, %loop ]
  %sum = phi i64 [ 0, %entry ], [ %total, %loop ]
  %pointer = inttoptr i64 %p to ptr
  %byte = load i8, ptr %pointer, align 1
  %word = zext i8 %byte to i64
  %total = add i64 %sum, %word
  %next = add i64 %p, %step
  %less = sub i64 %n, 1
  %stop = icmp eq i64 %less, 0
  br i1 %stop, label %done, label %loop
done:
  %result = phi i64 [ 0, %entry ], [ %total, %loop ]
  ret i64 %result
}
define i64 @choose(ptr %a, ptr %b, i1 %condition, i64 %offset) {
entry:
  %x = ptrtoint ptr %a to i64
  %y = ptrtoint ptr %b to i64
  %choice = select i1 %condition, i64 %x, i64 %y
  %address = sub i64 %choice, %offset
  %pointer = inttoptr i64 %address to ptr
  %result = ptrtoint ptr %pointer to i64
  ret i64 %result
}
define ptr @mixed(ptr %base, i64 %number, i1 %condition) {
  %address = ptrtoint ptr %base to i64
  %choice = select i1 %condition, i64 %address, i64 %number
  %pointer = inttoptr i64 %choice to ptr
  ret ptr %pointer
}
define ptr @two_addresses(ptr %base, ptr %other) {
  %a = ptrtoint ptr %base to i64
  %b = ptrtoint ptr %other to i64
  %sum = add i64 %a, %b
  %pointer = inttoptr i64 %sum to ptr
  ret ptr %pointer
}
define ptr @address_projection(ptr %base) {
  %address = ptrtoint ptr %base to i64
  %bits = and i64 %address, 7
  %sum = add i64 %address, %bits
  %pointer = inttoptr i64 %sum to ptr
  ret ptr %pointer
}
define ptr @narrow(ptr %base) {
  %address = ptrtoint ptr %base to i32
  %sum = add i32 %address, 8
  %pointer = inttoptr i32 %sum to ptr
  ret ptr %pointer
}
define ptr addrspace(1) @nonintegral(ptr addrspace(1) %base, i64 %offset) {
  %address = ptrtoint ptr addrspace(1) %base to i64
  %sum = add i64 %address, %offset
  %pointer = inttoptr i64 %sum to ptr addrspace(1)
  ret ptr addrspace(1) %pointer
}
define ptr addrspace(2) @short_index(ptr addrspace(2) %base, i64 %offset) {
  %address = ptrtoint ptr addrspace(2) %base to i64
  %sum = add i64 %address, %offset
  %pointer = inttoptr i64 %sum to ptr addrspace(2)
  ret ptr addrspace(2) %pointer
}
