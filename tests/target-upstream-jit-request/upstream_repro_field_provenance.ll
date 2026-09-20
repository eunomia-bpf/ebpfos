; SPDX-License-Identifier: MIT
; Minimal stock-LLVM reproducer for the BusyBox caller-frame-v1 verifier
; frontier (results/upstream-jit-caller-frame-v1-kvm-20260919: packed insn
; 713 "R6 invalid mem access 'scalar'", processed 1690 insns).
;
; This is the *field-provenance* refinement of the known-zero-base reject
; captured by upstream_repro_null_provenance.ll.  That fixture models the
; argument as "the null constant."  The real packed program is sharper, and
; that is the shape this fixture isolates:
;
;   * the caller (do_tmpfile, kernel/fs/namei.c:4807) declares a local
;     `struct path path`, calls path_lookupat(nd, flags, &path) which by VFS
;     contract fills BOTH path.mnt (offset 0) and path.dentry (offset 8),
;     then calls mnt_want_write(path.mnt);
;
;   * the packed program proves path.dentry (offset 8) is a live arena
;     pointer but path.mnt (offset 0) is the scalar 0 (packed insn 102152
;     `*(u64*)(r8+8)` -> R1=arena vs. 102159 `*(u64*)(r8+0)` -> R1=0);
;
;   * the mnt_want_write body (packed 712-713:  r6 = r1 ; r7 = *(u64*)(r6+8))
;     unconditionally loads at argument+8, so the proven-zero path.mnt base
;     is a sound "invalid mem access 'scalar'" reject.
;
; The root cause is NOT a stock-LLVM bug and NOT a stock-verifier bug.  The
; stock verifier is *soundly* rejecting a genuine null base.  The zero is a
; TRANSFORM ARTIFACT: the project packer loses the out-param write effect of
; path_lookupat on the caller's &path.mnt.  The write IS in the resolved IR --
; the resolved body ends with the success-only block
; `llvm.memcpy.p0.p0.i64(ptr %2, ptr %0, i64 16, ...)` at
; successor.resolved.ll:245197 (block %116), i.e. `*path = nd->path` copies
; BOTH fields, and that block is the only predecessor that returns 0.  So on
; the rc==0 path the callee does fill &path, and the caller's proven-zero
; path.mnt is therefore a lost effect, not source semantics.  The sibling
; path.dentry stays tracked, which is why only the field-0 (mnt) read is zero.
;
; This fixture brackets the minimal generic fix.  The shared provider body is
; the packed 712-713 shape (unconditional load at argument+8).  The two
; caller forms differ in exactly one thing: whether the callee's out-param
; write to object field 0 (path.mnt) is present.
;
;   * dropped caller: the callee fills only the sibling field 8 and DROPS
;     the write to field 0, so field 0 retains its zero-initialized value.
;     The provider's field load base is a known-zero scalar and the stock
;     verifier rejects it (the current 713 frontier).  The codegen fact: the
;     callee body contains NO store to offset 0.
;
;   * written caller: the callee also writes field 0 (the tracked
;     out-param).  The load of field 0 returns a live pointer and the
;     provider's field load is a valid pointer access, which the stock
;     verifier accepts.  The codegen fact: the callee body contains a store
;     to offset 0.
;
; The fix belongs on the project sidecar/packer side: track the out-param
; write effect of path_lookupat on &path.mnt so it carries a live pointer
; (or a possibly-NULL pointer with a dominating null-provenance guard),
; never a known-zero scalar.  That is the call-argument / out-param analogue
; of the existing copy-extent and trip-extent caller-side guard shapes.
target triple = "bpfel-unknown-none"

%struct.path_repro = type { ptr, ptr }

; Shared provider body, mirrored from the rejected packed insn 712-713:
; copy the pointer argument to a working register, then load the field at
; argument+8.  Single noinline internal definition, byte-identical for every
; caller, so the load shape is invariant across the two forms.
define internal void @upstream_repro_field_provider(ptr %head) noinline {
entry:
  %field = getelementptr i8, ptr %head, i64 8
  %value = load volatile i64, ptr %field, align 8
  %keep = add i64 %value, 1
  store volatile i64 %keep, ptr %field, align 8
  ret void
}

; Buggy callee (the packed path_lookupat): fills the sibling out-param field
; at offset 8 (path.dentry) with the valid value %sibval but DROPS the
; out-param write to offset 0 (path.mnt).  This is the transform defect: the
; callee fills &obj->dentry but never &obj->mnt, so the caller's mnt slot
; reads its zero-initialized value.
define internal void @upstream_repro_callee_dropped(ptr %obj, ptr %sibval) noinline {
entry:
  %sib = getelementptr inbounds %struct.path_repro, ptr %obj, i64 0, i32 1
  store volatile ptr %sibval, ptr %sib, align 8
  ; DEFECT: no store to offset 0 (path.mnt) - the dropped out-param write.
  ret void
}

; Fixed callee: fills the sibling field 8 AND writes field 0 (path.mnt) -
; the tracked out-param effect that the buggy packer loses.
define internal void @upstream_repro_callee_written(ptr %obj, ptr %sibval) noinline {
entry:
  %sib = getelementptr inbounds %struct.path_repro, ptr %obj, i64 0, i32 1
  %mnt = getelementptr inbounds %struct.path_repro, ptr %obj, i64 0, i32 0
  store volatile ptr %sibval, ptr %sib, align 8
  store volatile ptr %obj, ptr %mnt, align 8
  ret void
}

; Dropped caller (the current 713 frontier): zero-initialized object, callee
; fills only the sibling field, load of field 0 (path.mnt) reads back the
; zero value and is handed to the provider whose field load has a known-zero
; scalar base that the stock verifier rejects.
define dso_local void @upstream_repro_field_dropped(ptr %obj, ptr %sibval) noinline {
entry:
  call void @upstream_repro_callee_dropped(ptr %obj, ptr %sibval)
  %mnt_slot = getelementptr inbounds %struct.path_repro, ptr %obj, i64 0, i32 0
  %mnt = load ptr, ptr %mnt_slot, align 8
  call void @upstream_repro_field_provider(ptr %mnt)
  ret void
}

; Written caller (the minimal fix): the tracked out-param write makes the
; load of field 0 return a live pointer, so the provider's field load is a
; valid pointer access the stock verifier accepts.
define dso_local void @upstream_repro_field_written(ptr %obj, ptr %sibval) noinline {
entry:
  call void @upstream_repro_callee_written(ptr %obj, ptr %sibval)
  %mnt_slot = getelementptr inbounds %struct.path_repro, ptr %obj, i64 0, i32 0
  %mnt = load ptr, ptr %mnt_slot, align 8
  call void @upstream_repro_field_provider(ptr %mnt)
  ret void
}
