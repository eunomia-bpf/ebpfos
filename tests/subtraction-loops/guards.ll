; Guard the actual safety boundaries of pure subtraction summarization.
target triple = "x86_64-unknown-linux-gnu"

define i32 @guarded_nonzero(i32 %x, i32 %a) {
entry:
  %guard = icmp uge i32 %x, 7
  br i1 %guard, label %loop, label %done
loop:
  %r = phi i32 [ %x, %entry ], [ %next, %loop ]
  %count = phi i32 [ %a, %entry ], [ %increment, %loop ]
  %next = sub i32 %r, 7
  %increment = add i32 %count, 3
  %exit = icmp ult i32 %next, 7
  br i1 %exit, label %result, label %loop
result:
  %value = xor i32 %next, %increment
  ret i32 %value
done:
  ret i32 %a
}

; No entry guard: x<C causes wrapping subtraction, not floor(x/C).
define i32 @underflow(i32 %x, i32 %c) {
entry:
  br label %loop
loop:
  %r = phi i32 [ %x, %entry ], [ %next, %loop ]
  %next = sub i32 %r, %c
  %exit = icmp ult i32 %next, %c
  br i1 %exit, label %done, label %loop, !llvm.loop !0
done:
  ret i32 %next
}

; No source progress promise: a zero c may spin forever.
define i32 @zero_may_spin(i32 %x, i32 %c) {
entry:
  %guard = icmp uge i32 %x, %c
  br i1 %guard, label %loop, label %done
loop:
  %r = phi i32 [ %x, %entry ], [ %next, %loop ]
  %next = sub i32 %r, %c
  %exit = icmp ult i32 %next, %c
  br i1 %exit, label %done, label %loop
done:
  %result = phi i32 [ %x, %entry ], [ %next, %loop ]
  ret i32 %result
}

; The source performs one volatile store per iteration.
define i32 @volatile_effect(i32 %x, ptr %p) {
entry:
  %guard = icmp uge i32 %x, 7
  br i1 %guard, label %loop, label %done
loop:
  %r = phi i32 [ %x, %entry ], [ %next, %loop ]
  store volatile i32 %r, ptr %p
  %next = sub i32 %r, 7
  %exit = icmp ult i32 %next, 7
  br i1 %exit, label %done, label %loop, !llvm.loop !0
done:
  %result = phi i32 [ %x, %entry ], [ %next, %loop ]
  ret i32 %result
}

; Returning the value before the final subtraction is a different recurrence.
define i32 @previous_value(i32 %x) {
entry:
  %guard = icmp uge i32 %x, 7
  br i1 %guard, label %loop, label %done
loop:
  %r = phi i32 [ %x, %entry ], [ %next, %loop ]
  %next = sub i32 %r, 7
  %exit = icmp ult i32 %next, 7
  br i1 %exit, label %done, label %loop, !llvm.loop !0
done:
  %result = phi i32 [ %x, %entry ], [ %r, %loop ]
  ret i32 %result
}

; A strict backedge leaves a final value in [1, 7]; exact multiples differ.
define i32 @strict_guarded(i32 %x, i32 %a) {
entry:
  %guard = icmp ugt i32 %x, 7
  br i1 %guard, label %loop, label %done
loop:
  %r = phi i32 [ %x, %entry ], [ %next, %loop ]
  %count = phi i32 [ %a, %entry ], [ %increment, %loop ]
  %next = sub i32 %r, 7
  %increment = add i32 %count, 3
  %exit = icmp ule i32 %next, 7
  br i1 %exit, label %result, label %loop
result:
  %value = xor i32 %next, %increment
  ret i32 %value
done:
  ret i32 %a
}

; The false arm rejoins the guarded successor, so the guard proves nothing.
define i32 @rejoined_guard(i32 %x) {
entry:
  %guard = icmp uge i32 %x, 7
  br i1 %guard, label %checked, label %bypass
bypass:
  br label %checked
checked:
  br label %loop
loop:
  %r = phi i32 [ %x, %checked ], [ %next, %loop ]
  %next = sub i32 %r, 7
  %exit = icmp ult i32 %next, 7
  br i1 %exit, label %done, label %loop, !llvm.loop !0
done:
  ret i32 %next
}
!0 = distinct !{!0, !1}
!1 = !{!"llvm.loop.mustprogress"}
