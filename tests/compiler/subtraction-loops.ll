; RUN: %opt -load-pass-plugin=%constant_loops -passes='function(ebpfos-subtraction-loops),verify' -S %S/../subtraction-loops/guards.ll -o %t.ll 2>&1 | %FileCheck %s --check-prefix=DIAG
; RUN: %FileCheck %s --input-file=%t.ll
; RUN: %python -c "from tests.compiler.subtraction_semantics import check; check('%constant_loops')" | %FileCheck %s --check-prefix=SEMANTICS
; DIAG: SUBTRACTION_LOOPS guarded_nonzero loops=1
; DIAG-NEXT: SUBTRACTION_LOOPS zero_may_spin loops=1
; DIAG-NEXT: SUBTRACTION_LOOPS strict_guarded loops=1
; CHECK-LABEL: define i32 @guarded_nonzero(
; CHECK-LABEL: define i32 @zero_may_spin(
; CHECK: subtraction.zero
; CHECK: subtraction.positive
; CHECK-LABEL: define i32 @strict_guarded(
; CHECK: subtraction.quotient
; CHECK-LABEL: define i32 @rejoined_guard(
; CHECK: br i1 %exit
; SEMANTICS: Four excluded loops unchanged; zero-divisor path retained; 8192 defined arithmetic outputs match.
