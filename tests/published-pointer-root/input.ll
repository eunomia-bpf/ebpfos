target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
%descriptor = type { i64 }
@slot = global ptr null
@payload = global i64 0
@calls = global i64 0
@observer = external global i64
@seen = global i64 0
define internal noalias ptr @allocate(ptr %cache) alwaysinline {
 %null = icmp eq ptr %cache, null
 br i1 %null, label %none, label %body
body:
 %field = getelementptr %descriptor, ptr %cache, i64 0, i32 0
 %old = load volatile i64, ptr %field
 %next = add i64 %old, 1
 store volatile i64 %next, ptr %field
 %count = load volatile i64, ptr @calls
 %sum = add i64 %count, 1
 store volatile i64 %sum, ptr @calls
 ret ptr @payload
none:
 ret ptr null
}
define i64 @run() {
 %cache = load volatile ptr, ptr @slot
 %allocation = call noalias ptr @allocate(ptr %cache)
 %failed = icmp eq ptr %allocation, null
 br i1 %failed, label %failure, label %success
success:
 store volatile i64 77, ptr %allocation
 %observed = load volatile i64, ptr @observer
 store volatile i64 %observed, ptr @seen
 ret i64 77
failure:
 ret i64 0
}
