target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n8:16:32:64-S128"
declare void @source_add32(ptr, i32, ptr) "ebpfos.source.atomic"="add32"
declare void @source_sub32(ptr, i32, ptr) "ebpfos.source.atomic"="sub32"
declare i8 @source_subzero32(ptr, i32, ptr) "ebpfos.source.atomic"="subzero32"
declare i8 @source_addnegative32(ptr, i32, ptr) "ebpfos.source.atomic"="addnegative32"
declare void @source_add(ptr, i64, ptr) "ebpfos.source.atomic"="add64"
declare i8 @source_subzero(ptr, i64, ptr) "ebpfos.source.atomic"="subzero64"
declare i32 @source_xadd(ptr, i32, ptr) "ebpfos.source.atomic"="xadd32"
declare void @source_cmpxchg(ptr, ptr, i64, ptr, i64) "ebpfos.source.atomic"="cmpxchg64"
define i64 @operation(ptr %p) {
entry:
  %result = alloca { i8, i64 }, align 8
  %sibling = getelementptr i8, ptr %p, i64 8
  %aligned = load volatile i64, ptr %sibling, align 8
  %selector_slot = getelementptr i8, ptr %p, i64 16
  %selector = load volatile i64, ptr %selector_slot, align 1
  %marker = getelementptr i8, ptr %p, i64 24
  %choose = icmp eq i64 %selector, 0
  br i1 %choose, label %left, label %right
left:
  store volatile i64 17, ptr %marker, align 1
  br label %joined
right:
  store volatile i64 23, ptr %marker, align 1
  br label %joined
joined:
  %flagword = getelementptr i8, ptr %p, i64 8
  call void @source_add32(ptr %flagword, i32 1, ptr %flagword)
  call void @source_sub32(ptr %flagword, i32 1, ptr %flagword)
  %zero32 = call i8 @source_subzero32(ptr %flagword, i32 4, ptr %flagword)
  %negative32 = call i8 @source_addnegative32(ptr %flagword, i32 -1, ptr %flagword)
  %wrapped32 = call i8 @source_addnegative32(ptr %flagword, i32 1, ptr %flagword)
  call void @source_add32(ptr %flagword, i32 2147483647, ptr %flagword)
  %overflow32 = call i8 @source_addnegative32(ptr %flagword, i32 1, ptr %flagword)
  call void @source_add32(ptr %flagword, i32 -2147483648, ptr %flagword)
  call void @source_add32(ptr %flagword, i32 4, ptr %flagword)
  %oldslot = getelementptr { i8, i64 }, ptr %result, i32 0, i32 1
  call void @source_add(ptr %p, i64 1, ptr %p)
  %zero = call i8 @source_subzero(ptr %p, i64 2, ptr %p)
  call void @source_cmpxchg(ptr %result, ptr %p, i64 9, ptr %p, i64 6)
  %success = load i8, ptr %result, align 8
  %old = load i64, ptr %oldslot, align 8
  call void @source_cmpxchg(ptr %result, ptr %p, i64 11, ptr %p, i64 8)
  %failure = load i8, ptr %result, align 8
  %failedold = load i64, ptr %oldslot, align 8
  %p2 = getelementptr i8, ptr %p, i64 8
  %xold = call i32 @source_xadd(ptr %p2, i32 3, ptr %p2)
  %a = icmp eq i8 %zero, 0
  %b = icmp eq i8 %success, 1
  %c = icmp eq i64 %old, 6
  %d = icmp eq i8 %failure, 0
  %e = icmp eq i64 %failedold, 9
  %f = icmp eq i32 %xold, 4
  %ab = and i1 %a, %b
  %cd = and i1 %c, %d
  %ef = and i1 %e, %f
  %abcd = and i1 %ab, %cd
  %ok = and i1 %abcd, %ef
  %return = zext i1 %ok to i64
  %z32 = icmp eq i8 %zero32, 1
  %n32 = icmp eq i8 %negative32, 1
  %w32 = icmp eq i8 %wrapped32, 0
  %zn32 = and i1 %z32, %n32
  %o32 = icmp eq i8 %overflow32, 1
  %wo32 = and i1 %w32, %o32
  %all32 = and i1 %zn32, %wo32
  %all = and i1 %all32, %ok
  %final = zext i1 %all to i64
  ret i64 %final
}
