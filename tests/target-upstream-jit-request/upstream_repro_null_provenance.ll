; SPDX-License-Identifier: MIT
; Minimal stock-LLVM reproducer for the BusyBox caller-frame-v1 verifier
; frontier (results/upstream-jit-caller-frame-v1-kvm-20260919: packed insn
; 713 "R6 invalid mem access 'scalar'", processed 1690 insns, total_states
; 139).  This is the reject class left after commit b82bb75 monomorphized the
; shared-body pointer-class collision away: the v5 gate's "same insn cannot be
; used with different pointers" (insn 1043) is gone post-v5 (0 same-insn
; rejects in caller-frame-v1), and the new blocker is a *provenance* reject.
;
; The shared callee body (packed 712-713:  r6 = r1 ; r7 = *(u64 *)(r6 +8))
; unconditionally loads a field at argument+8.  One caller site (102178)
; hands it an argument that the upstream verifier proves is the scalar 0 on an
; explored path (R1=0 from a fp-16 stack slot the verifier tracks as known
; zero), so the body's load base is a known-zero scalar and the stock rule
; (kernel/bpf/verifier.c:7168-7172, the else branch of check_mem_access for a
; non-pointer base) soundly rejects it.  A second caller site passes a live
; object pointer, which the stock verifier accepts.
;
; Attribution:
;   * stock LLVM is correct - it faithfully emits the one noinline provider
;     body shared by both call sites and carries no pointer-provenance fact
;     through the load -> argument -> call boundary, so it cannot prove the
;     argument is a pointer;
;   * the stock Linux verifier is correct - a known-zero scalar base is a
;     genuine NULL-deref shape it must reject; it is not relaxing a
;     soundness property;
;   * the project sidecar/packer owns the fix: it must preserve the argument's
;     pointer provenance so it arrives as a (possibly-NULL) pointer rather
;     than a known-zero scalar, and emit a null-provenance guard that
;     dominates the call so the NULL path never reaches the body's
;     unconditional load.  That guard is the call-argument analogue of the
;     trip-extent / copy-extent caller-side guard shapes.
;
;   The three callers isolate that single differentiator.
target triple = "bpfel-unknown-none"

; Shared provider body, mirrored from the rejected packed insn 712-713:
; copy the pointer argument to a working register, then load the field at
; argument+8.  It is a single noinline internal definition, byte-identical
; for every caller, so the load shape is invariant across the three forms.
define internal void @upstream_repro_null_provider(ptr %head) noinline {
entry:
  %field = getelementptr i8, ptr %head, i64 8
  %value = load volatile i64, ptr %field, align 8
  %keep = add i64 %value, 1
  store volatile i64 %keep, ptr %field, align 8
  ret void
}

; Real call site: the argument is a live object pointer, so the provider's
; field load is a valid pointer access and the stock verifier accepts it.
define dso_local void @upstream_repro_null_real(ptr %head) noinline {
entry:
  call void @upstream_repro_null_provider(ptr %head)
  ret void
}

; Unguarded null call site: the argument is the null constant, which lowers
; to a known-zero scalar (mov rN, #0).  No guard dominates the call, so the
; provider's field load has a scalar base and the stock verifier rejects it.
define dso_local void @upstream_repro_null_unbounded(ptr %head) noinline {
entry:
  call void @upstream_repro_null_provider(ptr null)
  ret void
}
define dso_local void @upstream_repro_null_guarded(ptr %head) noinline {
entry:
  %isNull = icmp eq ptr %head, null
  br i1 %isNull, label %skip, label %do_call

do_call:
  call void @upstream_repro_null_provider(ptr %head)
  br label %skip

skip:
  ; NULL path: the object does not exist, so the field load is skipped.
  ret void
}
