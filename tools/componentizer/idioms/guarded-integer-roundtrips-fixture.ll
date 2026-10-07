; SPDX-License-Identifier: GPL-2.0-only
target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
target triple = "x86_64-unknown-linux-gnu"
define i64 @tail(i64 %length) {
entry:
  %small = icmp ult i64 %length, 32
  br i1 %small, label %direct, label %prepare
direct:
  ret i64 %length
prepare:
  %start = add i64 %length, -32
  br label %loop
loop:
  %count = phi i64 [ %start, %prepare ], [ %less, %loop ]
  %less = add i64 %count, -32
  %more = icmp ugt i64 %count, 31
  br i1 %more, label %loop, label %exit
exit:
  %narrow = trunc i64 %less to i32
  %restore = add i32 %narrow, 32
  %wide = zext i32 %restore to i64
  ret i64 %wide
}
define i64 @guarded(i64 %value) {
  %fits = icmp ult i64 %value, 4294967296
  br i1 %fits, label %yes, label %no
yes:
  %narrow = trunc i64 %value to i32
  %wide = zext i32 %narrow to i64
  ret i64 %wide
no:
  ret i64 99
}
define i32 @restored_narrow(i64 %value) {
  %fits = icmp ult i64 %value, 4294967296
  br i1 %fits, label %yes, label %no
yes:
  %less = add i64 %value, -32
  %narrow = trunc i64 %less to i32
  %restore = add i32 %narrow, 32
  ret i32 %restore
no:
  ret i32 99
}
define i64 @unknown(i64 %value) {
  %narrow = trunc i64 %value to i32
  %wide = zext i32 %narrow to i64
  ret i64 %wide
}
define i64 @different_addends(i64 %value) {
  %fits = icmp ult i64 %value, 32
  br i1 %fits, label %yes, label %no
yes:
  %less = add i64 %value, -32
  %narrow = trunc i64 %less to i32
  %restore = add i32 %narrow, 31
  %wide = zext i32 %restore to i64
  ret i64 %wide
no:
  ret i64 99
}
define i64 @frozen(i64 %value) {
  %fits = icmp ult i64 %value, 32
  br i1 %fits, label %yes, label %no
yes:
  %narrow = trunc i64 %value to i32
  %frozen = freeze i32 %narrow
  %wide = zext i32 %frozen to i64
  ret i64 %wide
no:
  ret i64 99
}
