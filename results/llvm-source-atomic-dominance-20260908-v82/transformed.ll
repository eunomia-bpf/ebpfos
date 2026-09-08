; ModuleID = '/tmp/opencode/v82c-atomic-execution/input.ll'
source_filename = "/tmp/opencode/v82c-atomic-execution/input.ll"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n8:16:32:64-S128"

declare void @source_add32(ptr, i32, ptr) #0

declare void @source_sub32(ptr, i32, ptr) #1

declare i8 @source_subzero32(ptr, i32, ptr) #2

declare i8 @source_addnegative32(ptr, i32, ptr) #3

declare void @source_add(ptr, i64, ptr) #4

declare i8 @source_subzero(ptr, i64, ptr) #5

declare i32 @source_xadd(ptr, i32, ptr) #6

declare void @source_cmpxchg(ptr, ptr, i64, ptr, i64) #7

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

left:                                             ; preds = %entry
  store volatile i64 17, ptr %marker, align 1
  br label %joined

right:                                            ; preds = %entry
  store volatile i64 23, ptr %marker, align 1
  br label %joined

joined:                                           ; preds = %right, %left
  %flagword = getelementptr i8, ptr %p, i64 8
  %0 = atomicrmw volatile add ptr %flagword, i32 1 seq_cst, align 8
  %1 = atomicrmw volatile sub ptr %flagword, i32 1 seq_cst, align 8
  %2 = atomicrmw volatile sub ptr %flagword, i32 4 seq_cst, align 8
  %ebpfos.atomic.new = sub i32 %2, 4
  %ebpfos.atomic.zero = icmp eq i32 %ebpfos.atomic.new, 0
  %ebpfos.atomic.flag = zext i1 %ebpfos.atomic.zero to i8
  %3 = atomicrmw volatile add ptr %flagword, i32 -1 seq_cst, align 8
  %ebpfos.atomic.new1 = add i32 %3, -1
  %ebpfos.atomic.zero2 = icmp slt i32 %ebpfos.atomic.new1, 0
  %ebpfos.atomic.flag3 = zext i1 %ebpfos.atomic.zero2 to i8
  %4 = atomicrmw volatile add ptr %flagword, i32 1 seq_cst, align 8
  %ebpfos.atomic.new4 = add i32 %4, 1
  %ebpfos.atomic.zero5 = icmp slt i32 %ebpfos.atomic.new4, 0
  %ebpfos.atomic.flag6 = zext i1 %ebpfos.atomic.zero5 to i8
  %5 = atomicrmw volatile add ptr %flagword, i32 2147483647 seq_cst, align 8
  %6 = atomicrmw volatile add ptr %flagword, i32 1 seq_cst, align 8
  %ebpfos.atomic.new7 = add i32 %6, 1
  %ebpfos.atomic.zero8 = icmp slt i32 %ebpfos.atomic.new7, 0
  %ebpfos.atomic.flag9 = zext i1 %ebpfos.atomic.zero8 to i8
  %7 = atomicrmw volatile add ptr %flagword, i32 -2147483648 seq_cst, align 8
  %8 = atomicrmw volatile add ptr %flagword, i32 4 seq_cst, align 8
  %oldslot = getelementptr { i8, i64 }, ptr %result, i32 0, i32 1
  %9 = atomicrmw volatile add ptr %p, i64 1 seq_cst, align 8
  %10 = atomicrmw volatile sub ptr %p, i64 2 seq_cst, align 8
  %ebpfos.atomic.new10 = sub i64 %10, 2
  %ebpfos.atomic.zero11 = icmp eq i64 %ebpfos.atomic.new10, 0
  %ebpfos.atomic.flag12 = zext i1 %ebpfos.atomic.zero11 to i8
  %11 = cmpxchg volatile ptr %p, i64 6, i64 9 seq_cst seq_cst, align 8
  %ebpfos.atomic.old = extractvalue { i64, i1 } %11, 0
  %ebpfos.atomic.success = extractvalue { i64, i1 } %11, 1
  %ebpfos.atomic.flag13 = zext i1 %ebpfos.atomic.success to i8
  %ebpfos.atomic.flag.slot = getelementptr { i8, i64 }, ptr %result, i32 0, i32 0
  store i8 %ebpfos.atomic.flag13, ptr %ebpfos.atomic.flag.slot, align 1
  %ebpfos.atomic.old.slot = getelementptr { i8, i64 }, ptr %result, i32 0, i32 1
  store i64 %ebpfos.atomic.old, ptr %ebpfos.atomic.old.slot, align 8
  %success = load i8, ptr %result, align 8
  %old = load i64, ptr %oldslot, align 8
  %12 = cmpxchg volatile ptr %p, i64 8, i64 11 seq_cst seq_cst, align 8
  %ebpfos.atomic.old14 = extractvalue { i64, i1 } %12, 0
  %ebpfos.atomic.success15 = extractvalue { i64, i1 } %12, 1
  %ebpfos.atomic.flag16 = zext i1 %ebpfos.atomic.success15 to i8
  %ebpfos.atomic.flag.slot17 = getelementptr { i8, i64 }, ptr %result, i32 0, i32 0
  store i8 %ebpfos.atomic.flag16, ptr %ebpfos.atomic.flag.slot17, align 1
  %ebpfos.atomic.old.slot18 = getelementptr { i8, i64 }, ptr %result, i32 0, i32 1
  store i64 %ebpfos.atomic.old14, ptr %ebpfos.atomic.old.slot18, align 8
  %failure = load i8, ptr %result, align 8
  %failedold = load i64, ptr %oldslot, align 8
  %p2 = getelementptr i8, ptr %p, i64 8
  %13 = atomicrmw volatile add ptr %p2, i32 3 seq_cst, align 8
  %a = icmp eq i8 %ebpfos.atomic.flag12, 0
  %b = icmp eq i8 %success, 1
  %c = icmp eq i64 %old, 6
  %d = icmp eq i8 %failure, 0
  %e = icmp eq i64 %failedold, 9
  %f = icmp eq i32 %13, 4
  %ab = and i1 %a, %b
  %cd = and i1 %c, %d
  %ef = and i1 %e, %f
  %abcd = and i1 %ab, %cd
  %ok = and i1 %abcd, %ef
  %return = zext i1 %ok to i64
  %z32 = icmp eq i8 %ebpfos.atomic.flag, 1
  %n32 = icmp eq i8 %ebpfos.atomic.flag3, 1
  %w32 = icmp eq i8 %ebpfos.atomic.flag6, 0
  %zn32 = and i1 %z32, %n32
  %o32 = icmp eq i8 %ebpfos.atomic.flag9, 1
  %wo32 = and i1 %w32, %o32
  %all32 = and i1 %zn32, %wo32
  %all = and i1 %all32, %ok
  %final = zext i1 %all to i64
  ret i64 %final
}

attributes #0 = { "ebpfos.source.atomic"="add32" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #1 = { "ebpfos.source.atomic"="sub32" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #2 = { "ebpfos.source.atomic"="subzero32" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #3 = { "ebpfos.source.atomic"="addnegative32" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #4 = { "ebpfos.source.atomic"="add64" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #5 = { "ebpfos.source.atomic"="subzero64" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #6 = { "ebpfos.source.atomic"="xadd32" "ebpfos.source.atomic.fully-lowered"="1" }
attributes #7 = { "ebpfos.source.atomic"="cmpxchg64" "ebpfos.source.atomic.fully-lowered"="1" }
