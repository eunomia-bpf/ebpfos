target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
%struct.kmem_cache = type { ptr, i32, i64, i32, i32, %struct.reciprocal_value, i32, i32, %union.anon, %union.anon, i32, i32, ptr, i32, i32, i32, ptr, %struct.list_head, [1 x %struct.list_head] }
%struct.reciprocal_value = type { i32, i8, i8 }
%union.anon = type { i32 }
%struct.list_head = type { ptr, ptr }
@slot = global ptr null
@payload = global i64 0
@calls = global i64 0
@observer = external global i32
@seen = global i64 0
@alias_seen = global i64 0
define internal noalias ptr @allocate(ptr %cache) alwaysinline {
 %null = icmp eq ptr %cache, null
 br i1 %null, label %none, label %body
body:
 %field = getelementptr %struct.kmem_cache, ptr %cache, i64 0, i32 3
 %value = load volatile i32, ptr %field
 %wide = zext i32 %value to i64
 store volatile i64 %wide, ptr @seen
 %count = load volatile i64, ptr @calls
 %sum = add i64 %count, 1
 store volatile i64 %sum, ptr @calls
 ret ptr @payload
none:
 ret ptr null
}
define i64 @run() {
 store volatile i32 42, ptr @observer
 %cache = load volatile ptr, ptr @slot
 %allocation = call noalias ptr @allocate(ptr %cache)
 %failed = icmp eq ptr %allocation, null
 br i1 %failed, label %failure, label %success
success:
 store volatile i64 77, ptr %allocation
 %observed = load volatile i32, ptr @observer
 %wide = zext i32 %observed to i64
 store volatile i64 %wide, ptr @alias_seen
 ret i64 77
failure:
 ret i64 0
}
