; ModuleID = '/tmp/opencode/v77-atomic-execution/input.ll'
source_filename = "/tmp/opencode/v77-atomic-execution/input.ll"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n8:16:32:64-S128"

declare void @source_add(ptr, i64, ptr) #0

declare i8 @source_subzero(ptr, i64, ptr) #1

declare i32 @source_xadd(ptr, i32, ptr) #2

declare void @source_cmpxchg(ptr, ptr, i64, ptr, i64) #3

define i64 @operation(ptr %p) {
entry:
  %sibling = getelementptr i8, ptr %p, i64 8
  %aligned = load volatile i64, ptr %sibling, align 8
  %result = alloca { i8, i64 }, align 8
  %oldslot = getelementptr { i8, i64 }, ptr %result, i32 0, i32 1
  %0 = atomicrmw volatile add ptr %p, i64 1 seq_cst, align 8
  %1 = atomicrmw volatile sub ptr %p, i64 2 seq_cst, align 8
  %ebpfos.atomic.new = sub i64 %1, 2
  %ebpfos.atomic.zero = icmp eq i64 %ebpfos.atomic.new, 0
  %ebpfos.atomic.flag = zext i1 %ebpfos.atomic.zero to i8
  %2 = cmpxchg volatile ptr %p, i64 6, i64 9 seq_cst seq_cst, align 8
  %ebpfos.atomic.old = extractvalue { i64, i1 } %2, 0
  %ebpfos.atomic.success = extractvalue { i64, i1 } %2, 1
  %ebpfos.atomic.flag1 = zext i1 %ebpfos.atomic.success to i8
  %ebpfos.atomic.flag.slot = getelementptr { i8, i64 }, ptr %result, i32 0, i32 0
  store i8 %ebpfos.atomic.flag1, ptr %ebpfos.atomic.flag.slot, align 1
  %ebpfos.atomic.old.slot = getelementptr { i8, i64 }, ptr %result, i32 0, i32 1
  store i64 %ebpfos.atomic.old, ptr %ebpfos.atomic.old.slot, align 8
  %success = load i8, ptr %result, align 8
  %old = load i64, ptr %oldslot, align 8
  %3 = cmpxchg volatile ptr %p, i64 8, i64 11 seq_cst seq_cst, align 8
  %ebpfos.atomic.old2 = extractvalue { i64, i1 } %3, 0
  %ebpfos.atomic.success3 = extractvalue { i64, i1 } %3, 1
  %ebpfos.atomic.flag4 = zext i1 %ebpfos.atomic.success3 to i8
  %ebpfos.atomic.flag.slot5 = getelementptr { i8, i64 }, ptr %result, i32 0, i32 0
  store i8 %ebpfos.atomic.flag4, ptr %ebpfos.atomic.flag.slot5, align 1
  %ebpfos.atomic.old.slot6 = getelementptr { i8, i64 }, ptr %result, i32 0, i32 1
  store i64 %ebpfos.atomic.old2, ptr %ebpfos.atomic.old.slot6, align 8
  %failure = load i8, ptr %result, align 8
  %failedold = load i64, ptr %oldslot, align 8
  %p2 = getelementptr i8, ptr %p, i64 8
  %4 = atomicrmw volatile add ptr %p2, i32 3 seq_cst, align 8
  %a = icmp eq i8 %ebpfos.atomic.flag, 0
  %b = icmp eq i8 %success, 1
  %c = icmp eq i64 %old, 6
  %d = icmp eq i8 %failure, 0
  %e = icmp eq i64 %failedold, 9
  %f = icmp eq i32 %4, 4
  %ab = and i1 %a, %b
  %cd = and i1 %c, %d
  %ef = and i1 %e, %f
  %abcd = and i1 %ab, %cd
  %ok = and i1 %abcd, %ef
  %return = zext i1 %ok to i64
  ret i64 %return
}

attributes #0 = { "ebpfos.source.atomic"="add64" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #1 = { "ebpfos.source.atomic"="subzero64" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #2 = { "ebpfos.source.atomic"="xadd32" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #3 = { "ebpfos.source.atomic"="cmpxchg64" "ebpfos.source.atomic.fully-lowered"="1" }
