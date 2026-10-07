; SPDX-License-Identifier: GPL-2.0-only
target triple = "x86_64-pc-linux-gnu"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
@leak = global i64 0
@pointer_leak = global ptr null
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture)
define i32 @decode(i64 %seed, ptr %out) noinline null_pointer_is_valid {
entry:
  %a = alloca [2 x i64], align 8
  %b = alloca [2 x i64], align 8
  call void @llvm.lifetime.start.p0(i64 16, ptr %a)
  call void @llvm.lifetime.start.p0(i64 16, ptr %b)
  %shift = lshr i64 %seed, 1
  %tag = and i64 %shift, 3
  %a_integer = ptrtoint ptr %a to i64
  %b_integer = ptrtoint ptr %b to i64
  %a_word = or i64 %a_integer, %tag
  %b_word = add i64 %b_integer, %tag
  store i64 %b_word, ptr %a, align 8
  store i64 %a_word, ptr %b, align 8
  %mode = and i64 %seed, 32
  %update = icmp ne i64 %mode, 0
  br i1 %update, label %writer, label %reader
writer:
  %other_shift = lshr i64 %seed, 3
  %other_tag = and i64 %other_shift, 3
  %other_word = or i64 %b_integer, %other_tag
  store i64 %other_word, ptr %a, align 8
  br label %reader
reader:
  %saved_a = phi i64 [ %b_word, %entry ], [ %other_word, %writer ]
  %which = and i64 %seed, 1
  %select_b = icmp ne i64 %which, 0
  %slot = select i1 %select_b, ptr %b, ptr %a
  %raw = load i64, ptr %slot, align 8
  %cleared = and i64 %raw, -4
  %decoded = inttoptr i64 %cleared to ptr
  %is_a = icmp eq ptr %decoded, %a
  %is_b = icmp eq ptr %decoded, %b
  %b_identity = select i1 %is_b, i32 2, i32 0
  %result = select i1 %is_a, i32 1, i32 %b_identity
  %post_a = load i64, ptr %a, align 8
  %post_b = load i64, ptr %b, align 8
  %unchanged_a = icmp eq i64 %post_a, %saved_a
  %unchanged_b = icmp eq i64 %post_b, %a_word
  %flag_a = zext i1 %unchanged_a to i64
  %flag_b = zext i1 %unchanged_b to i64
  %second = getelementptr i64, ptr %out, i64 1
  store i64 %flag_a, ptr %out, align 8
  store i64 %flag_b, ptr %second, align 8
  ret i32 %result
}
