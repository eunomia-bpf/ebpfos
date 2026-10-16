target triple = "bpf"
define i64 @projection(i64 %x) {
entry:
 %low = and i64 %x, 4294967295
 ret i64 %low
}
