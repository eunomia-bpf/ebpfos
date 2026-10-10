; SPDX-License-Identifier: GPL-2.0-only
; A direct seven-argument call with a pointer side effect. The frame pass
; must retain the call and preserve both the return value and stack write.
@_license = global [4 x i8] c"GPL\00", section "license"

define internal i64 @sum7(ptr %p, i64 %a, i64 %b, i64 %c,
                          i64 %d, i64 %e, i64 %f) {
entry:
  %initial = load i64, ptr %p
  %v1 = add i64 %initial, %a
  %v2 = add i64 %v1, %b
  %v3 = add i64 %v2, %c
  %v4 = add i64 %v3, %d
  %v5 = add i64 %v4, %e
  %v6 = add i64 %v5, %f
  store i64 %v6, ptr %p
  ret i64 %v6
}

define i32 @entry(ptr %ctx) section "syscall" {
entry:
  %slot = alloca i64
  store i64 5, ptr %slot
  %value = call i64 @sum7(ptr %slot, i64 1, i64 2, i64 4,
                           i64 8, i64 16, i64 32)
  %stored = load i64, ptr %slot
  %a = icmp eq i64 %value, 68
  %b = icmp eq i64 %stored, 68
  %both = and i1 %a, %b
  %result = select i1 %both, i32 68, i32 1
  ret i32 %result
}
