; SPDX-License-Identifier: MIT
; Minimal stock-LLVM reproducer for the BusyBox kfree/memset byte-block
; frontier (packed-instruction 134049: "R0 unbounded memory access").
;
; The kfree path builds a slab destination as  base = object + object_offset
; where object_offset is a u32 loaded from a slab field and therefore arrives
; unbounded at the provider call boundary (verifier var_off 0..0xffffffff,
; umax >= BPF_MAX_VAR_OFF = 1<<29).  The provider byte-block loop stores
; through that base register.  Stock LLVM and the stock verifier are both
; correct: the unbounded base is rejected and a base-offset bounded by a
; copy-extent guard is accepted.  The differentiator is entirely the
; caller-side base-offset bound, which is the copy-extent relation the
; project's sidecar/packer must establish.
target triple = "bpfel-unknown-none"

; Byte-block memset provider: 8 bytes per iteration, advanced by 8, byte
; stores at +0..+7.  Mirrors the __ebpfos_component_llvm_memset 134049
; tier (the compiler materialises the i64 pattern store as 8 aligned
; byte-stores when the destination is possibly unaligned).
define internal void @upstream_repro_copy_extent_provider(ptr %destination,
                                                          i8 %value,
                                                          i64 %length)
    noinline {
entry:
  br label %condition

condition:
  %index = phi i64 [ 0, %entry ], [ %next, %body ]
  %done = icmp uge i64 %index, %length
  br i1 %done, label %exit, label %body

body:
  %target = getelementptr i8, ptr %destination, i64 %index
  store volatile i8 %value, ptr %target, align 1
  %next = add i64 %index, 8
  br label %condition

exit:
  ret void
}

; Unbounded kfree shape: destination = slab + object_offset, object_offset and
; object_size arrive independently and unbounded (the ABI shape emitted by
; target_component_providers.py).  No copy-extent guard precedes pointer
; construction, so the byte-store base register's variable offset stays
; unbounded and the upstream verifier rejects the byte store.
define dso_local i64 @upstream_repro_copy_extent_unbounded(ptr %slab,
                                                           i32 %object_offset,
                                                           i32 %object_size)
    noinline {
entry:
  %offset64 = zext i32 %object_offset to i64
  %destination = getelementptr i8, ptr %slab, i64 %offset64
  %size64 = zext i32 %object_size to i64
  call void @upstream_repro_copy_extent_provider(ptr %destination, i8 0,
                                                 i64 %size64)
  ret i64 0
}

; Guarded shape: the 4064 limit is the fixture slab region extent.  The
; copy-extent guard  object_offset <= 4064  dominates pointer construction,
; so the byte-store base register's variable offset is a bounded scalar
; (< BPF_MAX_VAR_OFF) that the upstream verifier accepts.
define dso_local i64 @upstream_repro_copy_extent_guarded(ptr %slab,
                                                         i32 %object_offset,
                                                         i32 %object_size)
    noinline {
entry:
  %within = icmp ule i32 %object_offset, 4064
  br i1 %within, label %build, label %exit

build:
  %offset64 = zext i32 %object_offset to i64
  %destination = getelementptr i8, ptr %slab, i64 %offset64
  %size64 = zext i32 %object_size to i64
  call void @upstream_repro_copy_extent_provider(ptr %destination, i8 0,
                                                 i64 %size64)
  br label %exit

exit:
  ret i64 0
}
