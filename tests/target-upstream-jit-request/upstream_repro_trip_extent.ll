; SPDX-License-Identifier: MIT
; Minimal stock-LLVM reproducer for the BusyBox kfree/memset trip-count frontier
; (results/upstream-jit-alignedmemset-kvm-20260918: "processed 1000001 insn",
; total_states 40594, peak_states 359; terminal trip register R3
; smin=0 umin=0x16840 umax=0xffffffff, advancing +0x20 per wide-loop backedge).
;
; This is the residual blocker left after commit 473f12e widened the aligned
; memset stores (90 -> 9 per iteration).  The store *width* is no longer the
; driver: the aligned gate's peak_states *fell* to 359 yet still hit the 1M
; BPF_COMPLEXITY_LIMIT_INSNS cap, with 100% of the budget inside one component.
; What the verifier cannot bound is the *trip count*: the length argument's
; umax is 0xffffffff, so each wide-loop backedge produces a fresh register
; state and the pinned verifier's is_state_visited() never converges until the
; instruction cap (kernel verifier.c:8379-8413, 18333-18336).
;
; The shared provider mirrors the aligned __ebpfos_component_llvm_memset_p0_i64
; (wide 4 x u64 stride 32, word 1 x u64 stride 8, byte 1 x u8 stride 1).  It
; is a single noinline internal definition, byte-identical for both callers,
; so store width and store count are invariant across the two shapes.  The
; *only* difference is the caller-side trip-extent guard.
;
; Attribution:
;   * stock LLVM is correct - it faithfully emits length/stride as the trip
;     count and carries no extent fact in the IR, so it cannot bound it;
;   * the stock Linux verifier is correct - it soundly caps the unbounded
;     per-iteration state explosion instead of relaxing a soundness property;
;   * the project sidecar/packer owns the fix: it must prove the length
;     argument is <= a constant object extent and emit that bound as a
;     verifier-visible trip-extent guard (the bounded_scalar_address_offsets
;     shape, target_upstream_jit_request.py:5545, applied to a
;     (field - index) trip count instead of a strlen result).  Bounding the
;     length argument once bounds both the trip count and the width selector.
;
;   The two callers isolate that single differentiator.
target triple = "bpfel-unknown-none"

; Tiered memset provider, mirrored from the aligned
; __ebpfos_component_llvm_memset_p0_i64.  The wide tier (4 x u64, stride 32)
; is the dominant, 100%-of-budget gate path; the word (u64, stride 8) and
; byte (u8, stride 1) tiers cover the unaligned remainder.
define internal void @upstream_repro_trip_provider(ptr %destination, i8 %value,
                                                  i64 %length) noinline {
entry:
  %destination.bits = ptrtoint ptr %destination to i64
  %destination.low = and i64 %destination.bits, 7
  %destination.aligned = icmp eq i64 %destination.low, 0
  br i1 %destination.aligned, label %wide.condition, label %byte.condition

wide.condition:
  %wide.index = phi i64 [ 0, %entry ], [ %wide.next, %wide.body ]
  %wide.remaining = sub i64 %length, %wide.index
  %wide.ready = icmp uge i64 %wide.remaining, 32
  br i1 %wide.ready, label %wide.body, label %word.condition

wide.body:
  %wide.target.0 = getelementptr i8, ptr %destination, i64 %wide.index
  store volatile i64 0, ptr %wide.target.0, align 8
  %wide.index.8 = add i64 %wide.index, 8
  %wide.target.8 = getelementptr i8, ptr %destination, i64 %wide.index.8
  store volatile i64 0, ptr %wide.target.8, align 8
  %wide.index.16 = add i64 %wide.index, 16
  %wide.target.16 = getelementptr i8, ptr %destination, i64 %wide.index.16
  store volatile i64 0, ptr %wide.target.16, align 8
  %wide.index.24 = add i64 %wide.index, 24
  %wide.target.24 = getelementptr i8, ptr %destination, i64 %wide.index.24
  store volatile i64 0, ptr %wide.target.24, align 8
  %wide.next = add i64 %wide.index, 32
  br label %wide.condition

word.condition:
  %word.index = phi i64 [ %wide.index, %wide.condition ], [ %word.next, %word.body ]
  %word.remaining = sub i64 %length, %word.index
  %word.ready = icmp uge i64 %word.remaining, 8
  br i1 %word.ready, label %word.body, label %byte.condition

word.body:
  %word.target = getelementptr i8, ptr %destination, i64 %word.index
  store volatile i64 0, ptr %word.target, align 8
  %word.next = add i64 %word.index, 8
  br label %word.condition

byte.condition:
  %byte.index = phi i64 [ 0, %entry ], [ %word.index, %word.condition ],
                                 [ %byte.next, %byte.body ]
  %done = icmp uge i64 %byte.index, %length
  br i1 %done, label %exit, label %byte.body

byte.body:
  %byte.target = getelementptr i8, ptr %destination, i64 %byte.index
  store volatile i8 %value, ptr %byte.target, align 1
  %byte.next = add i64 %byte.index, 1
  br label %byte.condition

exit:
  ret void
}

; Unbounded kfree shape: length arrives as a runtime slab object_size field,
; zext'd to i64 with umax 0xffffffff at the call boundary.  No trip-extent
; guard dominates the provider call, so the wide-loop trip count is unbounded
; and the upstream verifier's per-backedge state never converges.
define dso_local void @upstream_repro_trip_unbounded(ptr %destination,
                                                    i32 %object_size)
    noinline {
entry:
  %length64 = zext i32 %object_size to i64
  call void @upstream_repro_trip_provider(ptr %destination, i8 0, i64 %length64)
  ret void
}

; Guarded kfree shape: the 4096 limit is the slab object extent (the
; sidecar-proven copy-extent bound).  The trip-extent guard  length <= 4096
; dominates the provider call, so the upstream verifier sees a constant
; trip-count upper bound (4096 / 32 wide iterations) and the wide-loop state
; dedupes at the backedge.  This is the concrete shape of the generic fix.
define dso_local void @upstream_repro_trip_guarded(ptr %destination,
                                                  i32 %object_size)
    noinline {
entry:
  %length64 = zext i32 %object_size to i64
  %over = icmp ugt i64 %length64, 4096
  br i1 %over, label %abort, label %call

call:
  call void @upstream_repro_trip_provider(ptr %destination, i8 0, i64 %length64)
  br label %done

abort:
  ret void

done:
  ret void
}
