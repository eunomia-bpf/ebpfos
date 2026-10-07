; SPDX-License-Identifier: GPL-2.0-only
target datalayout = "e-m:e-p:64:64-p1:64:64-p2:64:64:64:32-i64:64-n8:16:32:64-S128-ni:1"
target triple = "x86_64-unknown-linux-gnu"
@table = private constant [16 x i8] c"\00\01\02\03\04\05\06\07\08\09\0A\0B\0C\0D\0E\0F", align 16
define i32 @constant_loads() {
  %a = load i8, ptr inttoptr (i64 add (i64 ptrtoint (ptr @table to i64), i64 3) to ptr)
  %b = load i8, ptr getelementptr (i8, ptr inttoptr (i64 add (i64 ptrtoint (ptr @table to i64), i64 8) to ptr), i64 5)
  %address = or i64 ptrtoint (ptr @table to i64), 7
  %pointer = inttoptr i64 %address to ptr
  %c = load i8, ptr %pointer
  %x = zext i8 %a to i32
  %y = zext i8 %b to i32
  %z = zext i8 %c to i32
  %xy = add i32 %x, %y
  %xyz = add i32 %xy, %z
  ret i32 %xyz
}
define i64 @offset_phi(ptr %base, i1 %condition) {
entry:
  %address = ptrtoint ptr %base to i64
  br i1 %condition, label %left, label %right
left:
  %add = add i64 %address, 15
  %a = inttoptr i64 %add to ptr
  br label %join
right:
  %sub = sub i64 %address, 17
  %b = inttoptr i64 %sub to ptr
  br label %join
join:
  %p = phi ptr [ %a, %left ], [ %b, %right ]
  %result = ptrtoint ptr %p to i64
  ret i64 %result
}
define i64 @unknown_or(ptr %base) {
  %address = ptrtoint ptr %base to i64
  %tag = or i64 %address, 7
  %pointer = inttoptr i64 %tag to ptr
  %result = ptrtoint ptr %pointer to i64
  ret i64 %result
}
define ptr @narrow(ptr %base) {
  %address = ptrtoint ptr %base to i32
  %offset = add i32 %address, 8
  %pointer = inttoptr i32 %offset to ptr
  ret ptr %pointer
}
define ptr addrspace(1) @nonintegral(ptr addrspace(1) %base) {
  %address = ptrtoint ptr addrspace(1) %base to i64
  %offset = add i64 %address, 8
  %pointer = inttoptr i64 %offset to ptr addrspace(1)
  ret ptr addrspace(1) %pointer
}
define ptr addrspace(2) @short_index(ptr addrspace(2) %base) {
  %address = ptrtoint ptr addrspace(2) %base to i64
  %offset = add i64 %address, 4294967304
  %pointer = inttoptr i64 %offset to ptr addrspace(2)
  ret ptr addrspace(2) %pointer
}
