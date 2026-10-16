define i64 @mask(i64 %x) {
 %a = and i64 %x, 4294967295
 ret i64 %a
}
define i64 @explicit_width(i64 %x) {
 %a = trunc i64 %x to i32
 %b = zext i32 %a to i64
 ret i64 %b
}
define i64 @consumer_width(i64 %x, i32 %y) {
 %a = trunc i64 %x to i32
 %b = add i32 %a, %y
 %c = zext i32 %b to i64
 ret i64 %c
}
declare i32 @llvm.bpf.passthrough.i32.i32(i32,i32)
define i64 @kept_width(i64 %x) {
 %a = trunc i64 %x to i32
 %b = call i32 @llvm.bpf.passthrough.i32.i32(i32 0,i32 %a)
 %c = zext i32 %b to i64
 ret i64 %c
}
define i64 @typed_move(i64 %x) {
 %a = trunc i64 %x to i32
 %b = call i32 asm "$0 = $1", "=r,r"(i32 %a)
 %c = zext i32 %b to i64
 ret i64 %c
}
