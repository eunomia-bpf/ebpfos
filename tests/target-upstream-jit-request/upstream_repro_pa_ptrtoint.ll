; SPDX-License-Identifier: MIT
; Minimal stock-LLVM reproducer for the current 1106-instruction frontier:
; the __pa()/kfree integer-consumption reject at packed insn 16078
; (results/upstream-jit-soundfix-kvm-20260918/stdout.log:317-322):
;
;   16074: (79) r2 = *(u64 *)(r1 +0)   ; r2 = a word from the runtime layout
;   16075: (b7) r1 = -2147483648       ; INT32_MIN
;   16076: (1f) r1 -= r2                ; r1 = INT32_MIN - word  -> smin unbounded
;   16077: (bf) r2 = r6                 ; r2 = map_value (the __pa object base)
;   16078: (0f) r2 += r1
;     "math between map_value pointer and register with unbounded min value
;      is not allowed"
;
; Source shape of __pa(addr): the object base is a *pointer* (a map_value
; register at the call site); the page_offset_base arrives as an independent
; i64 scalar loaded from the runtime layout (unbounded at the call boundary).
; The integer-consumption point is the  sub  that feeds the physical address.
;
; Attribution the fixture isolates:
;   * stock LLVM emits  base_reg +/- unbounded_scalar_reg  with no copy-extent
;     guard, because the ABI carries the base and the offset base independently
;     and the source has no object-extent relation to preserve. Not an LLVM bug.
;   * the reject is the *stock* check_reg_sane_offset_scalar rule
;     (kernel/bpf/verifier.c:14001-14028, no eBPFOS delta) firing on an
;     unbounded-min addend. It is a soundness property, not a delta.
;   * the upstream-legal fix projects the addend to a bounded scalar (the
;     contributor const-0 / 32-bit truncation) at the integer-consumption copy; the
;     stock rule then accepts. See test_upstream_repro_pa_ptrtoint.py.
target triple = "bpfel-unknown-none"

define dso_local i64 @upstream_repro_pa_ptrtoint(ptr %object,
                                                  i64 %page_offset_base)
    noinline {
entry:
  ; ptrtoint of the pointer param -> the object base consumed as an integer;
  ; the sub feeds the physical address. No guard precedes it.
  %base = ptrtoint ptr %object to i64
  %pa = sub i64 %base, %page_offset_base
  ret i64 %pa
}
