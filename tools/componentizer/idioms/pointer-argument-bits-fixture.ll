; SPDX-License-Identifier: GPL-2.0-only
target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
target triple = "x86_64-unknown-linux-gnu"
@storage = internal global [256 x i8] zeroinitializer, align 16
@escaped_address = global ptr @escaped
define internal i64 @project(ptr %p) noinline {
  %address = ptrtoint ptr %p to i64
  %small = and i64 %address, 1
  %large = and i64 %address, 7
  %value = load i8, ptr %p, align 1
  %word = zext i8 %value to i64
  %sum = add i64 %small, %large
  %result = add i64 %sum, %word
  ret i64 %result
}
define i64 @entry(i64 %index, i8 %value) {
  %offset = and i64 %index, 63
  %p = getelementptr i8, ptr @storage, i64 %offset
  store i8 %value, ptr %p, align 1
  %first = call i64 @project(ptr %p)
  %second = call i64 @project(ptr @storage)
  %result = add i64 %first, %second
  ret i64 %result
}
define internal i64 @unknown(ptr %p) noinline {
  %address = ptrtoint ptr %p to i64
  %bits = and i64 %address, 7
  ret i64 %bits
}
define i64 @unknown_entry(ptr %p) {
  %a = call i64 @unknown(ptr @storage)
  %b = call i64 @unknown(ptr %p)
  %r = add i64 %a, %b
  ret i64 %r
}
define i64 @public(ptr %p) noinline {
  %address = ptrtoint ptr %p to i64
  %bits = and i64 %address, 7
  ret i64 %bits
}
define internal i64 @escaped(ptr %p) noinline {
  %address = ptrtoint ptr %p to i64
  %bits = and i64 %address, 7
  ret i64 %bits
}
define i64 @escaped_entry() {
  %a = call i64 @escaped(ptr @storage)
  ret i64 %a
}
define internal i64 @full_abi(ptr %p, i64 %a, i64 %b, i64 %c, i64 %d) noinline {
  %address = ptrtoint ptr %p to i64
  %bits = and i64 %address, 7
  ret i64 %bits
}
define i64 @full_entry() {
  %a = call i64 @full_abi(ptr @storage, i64 1, i64 2, i64 3, i64 4)
  ret i64 %a
}
