; SPDX-License-Identifier: GPL-2.0-only
target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
target triple = "x86_64-unknown-linux-gnu"
define i32 @guarded(ptr %buffer, i32 %input) {
entry:
  %scaled = and i32 %input, 56
  %empty = icmp eq i32 %scaled, 0
  br i1 %empty, label %exit, label %prepare
prepare:
  %words = lshr exact i32 %scaled, 3
  br label %loop
loop:
  %count = phi i32 [ %words, %prepare ], [ %less, %loop ]
  %index = phi i32 [ 0, %prepare ], [ %next, %loop ]
  %wide = zext i32 %index to i64
  %p = getelementptr i8, ptr %buffer, i64 %wide
  %byte = trunc i32 %count to i8
  store i8 %byte, ptr %p, align 1
  %less = sub i32 %count, 1
  %next = add i32 %index, 1
  %finished = icmp eq i32 %less, 0
  br i1 %finished, label %exit, label %loop
exit:
  %result = phi i32 [ 0, %entry ], [ %next, %loop ]
  ret i32 %result
}
define i32 @unknown_low_bits(i32 %input) {
entry:
  %zero = icmp ne i32 %input, 0
  br i1 %zero, label %yes, label %no
yes:
  %shift = lshr i32 %input, 3
  ret i32 %shift
no:
  ret i32 0
}
define i32 @before_guard(i32 %input) {
  %scaled = and i32 %input, 56
  %shift = lshr i32 %scaled, 3
  %zero = icmp eq i32 %scaled, 0
  %result = select i1 %zero, i32 99, i32 %shift
  ret i32 %result
}
