; SPDX-License-Identifier: MIT
; Minimal stock-LLVM reproducer for the residual BusyBox percpu-slot frontier
; (results/jit-publish-typed-write-priority-65ff-8g-kvm-20260920: "BPF program
; is too large. Processed 1000001 insn", errno=28, max_states_per_insn 4,
; total_states 56971, peak_states 167788; the terminal register pair at packed
; 61830-61831 is  w8 += 1 ; if w8 s<= w9 goto <body>, with w9 loaded once,
; before the loop, as a 32-bit word out of the slot-1 runtime layout).
;
; This is the same *class* as upstream_repro_trip_extent.ll: the verifier
; cannot bound a loop whose trip count comes from a scalar it can only see as
; an unknown range, so each backedge produces a fresh per-register state and
; the pinned verifier's is_state_visited() never converges before the
; BPF_COMPLEXITY_LIMIT_INSNS cap (kernel verifier.c, the 1000000 limit).
;
; What is different -- and is the whole point of this fixture -- is where the
; bound lives in the source.  The trip-extent case reads a *heap object field*
; through a pointer the sidecar has already authenticated.  Here the bound is
; a file-scope `__ro_after_init` scalar:
;
;     kernel/mm/percpu.c:137   static int pcpu_free_slot __ro_after_init;
;     kernel/mm/percpu.c:2683  pcpu_free_slot = pcpu_sidelined_slot + 1;
;     kernel/mm/percpu.c:1816  for (slot = pcpu_size_to_slot(size);
;                                   slot <= pcpu_free_slot; slot++)
;
; It is assigned exactly once, during percpu setup, and never again: the
; comment on the declaration and the single writer are the whole proof.  The
; successor runtime already materializes it as a 4-byte object in
; `.data..ro_after_init` (runtime-symbols: name=pcpu_free_slot, bytes=4,
; virtual_offset 7408464, section `.data..ro_after_init`), and the request
; reads it at 11 packed sites, one of which is the loop bound (`LDX_W` at
; 61829, feeding the `w8 s<= w9` compare at 61831).
;
; Attribution:
;   * stock LLVM is correct - `pcpu_free_slot` is an ordinary `int` load in
;     the IR, carries no constant and no range fact, so LLVM faithfully emits
;     a register compare against an unknown scalar;
;   * the stock Linux verifier is correct - it soundly stops the unbounded
;     per-iteration state explosion rather than relaxing a soundness property;
;   * the project sidecar/packer owns the fix: a value that is
;     `__ro_after_init` (written once before any bpf() call and never after)
;     is a *runtime constant*, and the request must either materialize it as
;     an immediate or emit one dominating range guard
;     (`if w9 > CONST goto ...`) before the loop, exactly the
;     bounded_scalar_address_offsets shape this lane already modelled for the
;     trip-extent case.  The bound is a property of the object, not of the
;     loop, so it is derivable from the runtime symbol table alone.
;
; The shared provider is a single noinline internal definition, byte-identical
; for both callers, so the loop shape and body are invariant across the two
; forms; the *only* difference is the caller-side bound guard.
target datalayout = "e-m:e-p270:32:32-i64:64-n8:16:32:64-S128"
target triple = "bpfel-unknown-none"

@pcpu_free_slot = external global i32, align 4

; Shared walk body, mirrored from the packed 61832-61888 shape: index the
; arena by a shifted slot value, load the word there, and loop until the word
; equals the base pointer (the sentinel test).  Single noinline definition so
; the loop body is byte-identical for both callers.
define internal void @upstream_repro_slot_provider(ptr %base, i32 %start,
                                                   i32 %bound) noinline {
entry:
  br label %loop

loop:
  %slot = phi i32 [ %start, %entry ], [ %next, %loop ]
  %index = zext i32 %slot to i64
  %scaled = shl i64 %index, 4
  %cell = getelementptr i8, ptr %base, i64 %scaled
  %word = load volatile i64, ptr %cell, align 8
  %next = add i32 %slot, 1
  %cell.address = ptrtoint ptr %cell to i64
  %is_sentinel = icmp eq i64 %word, %cell.address
  %more = icmp sle i32 %next, %bound
  %continue = and i1 %more, %is_sentinel
  br i1 %continue, label %loop, label %done

done:
  ret void
}

; Unbounded caller (the current frontier): read `pcpu_free_slot` from memory
; and hand it to the provider as the loop bound with no range fact.  The
; verifier sees only "an i32 of unknown range", so the per-backedge state
; never converges and the program is rejected at the instruction cap.
define dso_local void @upstream_repro_slot_unbounded(ptr %base, i32 %start)
    noinline {
entry:
  %bound = load volatile i32, ptr @pcpu_free_slot, align 4
  call void @upstream_repro_slot_provider(ptr %base, i32 %start, i32 %bound)
  ret void
}

; Bounded caller (the minimal fix): prove the loaded value is within the
; constant slot ceiling before the provider call, so the verifier tracks the
; bound as a bounded scalar and the per-backedge state dedupes.  The constant
; is the value the runtime image materializes for this `__ro_after_init`
; object; the guard is the verifier-visible form of that fact.
define dso_local void @upstream_repro_slot_bounded(ptr %base, i32 %start)
    noinline {
entry:
  %bound = load volatile i32, ptr @pcpu_free_slot, align 4
  %too_large = icmp sgt i32 %bound, 64
  br i1 %too_large, label %refuse, label %walk

walk:
  call void @upstream_repro_slot_provider(ptr %base, i32 %start, i32 %bound)
  ret void

refuse:
  ret void
}
