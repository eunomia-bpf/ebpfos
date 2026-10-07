; Syntactic analysis controls only: no scheduling code is executed here.
define void @schedule() { ret void }
@scheduled = alias void (), ptr @schedule
declare i64 @schedule_timeout(i64)
declare void @preempt_schedule()
declare void @schedule.llvm.7()
declare void @consume(i64)
declare void @consume_ptr(ptr)
declare i32 @personality(...)
declare void @llvm.dbg.value(metadata, metadata, metadata)

define i64 @straight(i64 %input, ptr %out) {
  %keep = add i64 %input, 5
  %dead = mul i64 %input, 6
  call void @schedule()
  store i64 %keep, ptr %out
  ret i64 %keep
}
define i64 @result_only(i64 %input) {
  %result = call i64 @schedule_timeout(i64 %input)
  ret i64 %result
}
define i64 @result_and_old(i64 %input) {
  %result = call i64 @schedule_timeout(i64 %input)
  %sum = add i64 %input, %result
  ret i64 %sum
}
define i64 @phi_edges(i1 %choose, i64 %a, i64 %b) {
entry:
  br i1 %choose, label %left, label %right
left:
  %left_value = add i64 %a, 1
  call void @schedule()
  br label %join
right:
  %right_value = add i64 %b, 2
  br label %join
join:
  %chosen = phi i64 [ %left_value, %left ], [ %right_value, %right ]
  ret i64 %chosen
}
define i64 @loop_progress(i64 %start, i64 %limit) {
entry:
  br label %loop
loop:
  %progress = phi i64 [ %start, %entry ], [ %next, %loop ]
  call void @schedule()
  %next = add i64 %progress, 1
  %condition = icmp ult i64 %next, %limit
  br i1 %condition, label %loop, label %done
done:
  ret i64 %next
}
define void @loop_redefines(ptr %input, ptr %condition) {
entry:
  br label %loop
loop:
  %old = load volatile i64, ptr %input
  call void @consume(i64 %old)
  call void @schedule()
  %again = load volatile i1, ptr %condition
  br i1 %again, label %loop, label %done
done:
  ret void
}
define void @alloca_not_ssa_live() {
  %slot = alloca i64
  store i64 0, ptr %slot
  call void @consume_ptr(ptr %slot)
  call void @schedule()
  ret void
}
define void @alias_call(ptr %only_callee_uses) {
  call void @consume_ptr(ptr %only_callee_uses)
  call void @scheduled()
  ret void
}
define void @compiler_clone() {
  call void @schedule.llvm.7()
  ret void
}
define void @preemption() {
  call void @preempt_schedule()
  ret void
}
define void @unclassified(ptr %target, i64 %input) {
  call void %target()
  call void @consume(i64 %input)
  ret void
}
define i64 @invoke_wait(i64 %input) personality ptr @personality {
  %result = invoke i64 @schedule_timeout(i64 %input) to label %ok unwind label %failed
ok:
  %sum = add i64 %result, %input
  ret i64 %sum
failed:
  %exception = landingpad { ptr, i32 } cleanup
  ret i64 %input
}

; A removed variable location must not become a value or crash the census.
define void @debug_cleared() !dbg !4 {
  call void @llvm.dbg.value(metadata !{}, metadata !7, metadata !DIExpression()), !dbg !8
  call void @schedule(), !dbg !8
  ret void, !dbg !8
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!9}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !1, producer: "control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "wait-control.c", directory: "/controls")
!4 = distinct !DISubprogram(name: "debug_cleared", scope: !1, file: !1, line: 1, type: !5, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!5 = !DISubroutineType(types: !{})
!6 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!7 = !DILocalVariable(name: "cleared", scope: !4, file: !1, line: 1, type: !6)
!8 = !DILocation(line: 1, column: 1, scope: !4)
!9 = !{i32 2, !"Debug Info Version", i32 3}

; The caller retains its own values while a nested helper reaches a wait.
define i64 @nested_caller(i64 %input, ptr %out) {
  %saved = add i64 %input, 9
  %result = call i64 @result_only(i64 %input)
  store i64 %saved, ptr %out
  %sum = add i64 %saved, %result
  ret i64 %sum
}
@wait_wrapper = alias i64 (i64), ptr @result_only
define i64 @nested_alias(i64 %input) {
  %result = call i64 @wait_wrapper(i64 %input)
  %sum = add i64 %result, %input
  ret i64 %sum
}
define void @wait_cycle_a(i1 %condition, ptr %saved) {
  call void @wait_cycle_b(i1 %condition, ptr %saved)
  call void @consume_ptr(ptr %saved)
  ret void
}
define void @wait_cycle_b(i1 %condition, ptr %saved) {
  br i1 %condition, label %wait, label %recurse
wait:
  call void @schedule()
  ret void
recurse:
  call void @wait_cycle_a(i1 %condition, ptr %saved)
  ret void
}
define void @closed_cycle() {
  call void @closed_cycle()
  ret void
}
declare void @unknown_helper()
define void @opaque_helper() {
  call void @unknown_helper()
  ret void
}
