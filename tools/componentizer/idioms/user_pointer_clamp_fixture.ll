target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

define ptr @clamp_ptr(ptr %input, i64 %limit) {
  %result = call ptr asm "cmp $1,$0\0A\09cmova $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %limit, ptr %input)
  ret ptr %result
}

define i64 @clamp_word(i64 %input, i64 %limit) {
  %result = call i64 asm "cmp $1,$0\0A\09cmova $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(i64 %limit, i64 %input)
  ret i64 %result
}

define ptr @clamp_pointer_limit(ptr %input, ptr %limit) {
  %result = call ptr asm "cmp $1,$0\0A\09cmova $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(ptr %limit, ptr %input)
  ret ptr %result
}

define i64 @clamp_word_pointer_limit(i64 %input, ptr %limit) {
  %result = call i64 asm "cmp $1,$0\0A\09cmova $1,$0", "=r,r,0,~{dirflag},~{fpsr},~{flags}"(ptr %limit, i64 %input)
  ret i64 %result
}
