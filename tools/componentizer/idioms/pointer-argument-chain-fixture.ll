target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
target triple = "x86_64-unknown-linux-gnu"
@storage = internal global [256 x i8] zeroinitializer, align 256
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)

define internal i64 @chain_leaf(ptr %p, ptr %q, i8 %value) noinline {
  store i8 %value, ptr %p
  %changed = xor i8 %value, 85
  store i8 %changed, ptr %q
  %left_address = ptrtoint ptr %p to i64
  %right_address = ptrtoint ptr %q to i64
  %left_byte = trunc i64 %left_address to i8
  %right_byte = trunc i64 %right_address to i8
  %difference = sub i8 %left_byte, %right_byte
  %signed = sext i8 %difference to i64
  %left = zext i8 %left_byte to i64
  %right = zext i8 %right_byte to i64
  %a = load i8, ptr %p
  %b = load i8, ptr %q
  %av = zext i8 %a to i64
  %bv = zext i8 %b to i64
  %sum0 = add i64 %left, %right
  %sum1 = add i64 %sum0, %signed
  %sum2 = add i64 %sum1, %av
  %sum3 = add i64 %sum2, %bv
  ret i64 %sum3
}
define internal i64 @chain_middle(ptr %p, ptr %q, i8 %value) noinline {
  %result = tail call i64 @chain_leaf(ptr %p, ptr %q, i8 %value)
  %index = zext i8 %value to i64
  %known = getelementptr i8, ptr @storage, i64 %index
  %second = call i64 @chain_leaf(ptr %known, ptr %q, i8 %value)
  %sum = add i64 %result, %second
  ret i64 %sum
}
define internal i64 @chain_outer(ptr %p, ptr %q, i8 %value) noinline {
  %result = call i64 @chain_middle(ptr %p, ptr %q, i8 %value)
  ret i64 %result
}
define i64 @chain_entry(i64 %left, i64 %right, i8 %value, ptr %output) {
  %l = and i64 %left, 255
  %r = and i64 %right, 255
  %p = getelementptr i8, ptr @storage, i64 %l
  %q = getelementptr i8, ptr @storage, i64 %r
  %result = call i64 @chain_outer(ptr %p, ptr %q, i8 %value)
  call void @llvm.memcpy.p0.p0.i64(ptr %output, ptr @storage, i64 256, i1 false)
  ret i64 %result
}

; One aligned caller does not prove a second unknown public caller's pointer.
define internal i64 @unknown_leaf(ptr %p) noinline {
  %address = ptrtoint ptr %p to i64
  %bits = and i64 %address, 7
  ret i64 %bits
}
define internal i64 @unknown_forward(ptr %p) noinline {
  %result = call i64 @unknown_leaf(ptr %p)
  ret i64 %result
}
define i64 @unknown_entry(ptr %p) {
  %known = call i64 @unknown_forward(ptr @storage)
  %unknown = call i64 @unknown_forward(ptr %p)
  %result = add i64 %known, %unknown
  ret i64 %result
}

define internal i64 @limited_leaf(ptr %p) noinline {
  %address = ptrtoint ptr %p to i64
  %bits = and i64 %address, 7
  ret i64 %bits
}
define internal i64 @limited_forward(ptr %p, i64 %a, i64 %b, i64 %c, i64 %d) noinline {
  %result = call i64 @limited_leaf(ptr %p)
  ret i64 %result
}
define i64 @limited_entry() {
  %result = call i64 @limited_forward(ptr @storage, i64 0, i64 0, i64 0, i64 0)
  ret i64 %result
}

; A caller cycle cannot establish an inductive input fact in this rule.
define internal i64 @cycle_a(ptr %p) noinline {
  %address = ptrtoint ptr %p to i64
  %bits = and i64 %address, 7
  %child = call i64 @cycle_b(ptr %p)
  %result = add i64 %bits, %child
  ret i64 %result
}
define internal i64 @cycle_b(ptr %p) noinline {
  %result = call i64 @cycle_a(ptr %p)
  ret i64 %result
}
define i64 @cycle_entry() {
  %result = call i64 @cycle_a(ptr @storage)
  ret i64 %result
}
