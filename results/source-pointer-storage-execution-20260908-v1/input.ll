target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
@a = internal global i64 11
@b = internal global i64 29
@slot = internal global ptr @a
define i64 @run(ptr %choice) {
 %bits = load volatile i64, ptr %choice
 %choose = icmp ne i64 %bits, 0
 %p = select i1 %choose, ptr @a, ptr @b
 store volatile ptr %p, ptr @slot
 %live = load volatile ptr, ptr @slot
 %value = load i64, ptr %live
 ret i64 %value
}