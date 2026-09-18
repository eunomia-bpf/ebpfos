; SPDX-License-Identifier: MIT
; Minimal stock-LLVM reproducer for the BusyBox kfree/memset frontier.
target triple = "bpfel-unknown-none"

; This is the ABI shape emitted by target_component_providers.py.  The
; destination offset and length arrive independently, so LLVM has no object
; extent relation to preserve in the generated BPF.
define dso_local i64 @upstream_repro_unbounded(ptr %arena, i32 %offset,
                                                i32 %length) noinline {
entry:
  %offset64 = zext i32 %offset to i64
  %destination = getelementptr i8, ptr %arena, i64 %offset64
  %length64 = zext i32 %length to i64
  call void @upstream_repro_memset(ptr %destination, i8 0, i64 %length64)
  ret i64 0
}

; The 4064 limit is derived from the fixture's 4096-byte region minus the
; fixed 32-byte effect.  The comparison dominates pointer construction, which
; gives the upstream verifier a scalar upper bound before ADD64_REG.
define dso_local i64 @upstream_repro_bounded(ptr %arena, i32 %offset) noinline {
entry:
  %within = icmp ule i32 %offset, 4064
  br i1 %within, label %write, label %exit

write:
  %offset64 = zext i32 %offset to i64
  %destination = getelementptr i8, ptr %arena, i64 %offset64
  call void @upstream_repro_memset(ptr %destination, i8 0, i64 32)
  br label %exit

exit:
  ret i64 0
}

define internal void @upstream_repro_memset(ptr %destination, i8 %value,
                                             i64 %length) noinline {
entry:
  br label %condition

condition:
  %index = phi i64 [ 0, %entry ], [ %next, %body ]
  %done = icmp uge i64 %index, %length
  br i1 %done, label %exit, label %body

body:
  %target = getelementptr i8, ptr %destination, i64 %index
  store volatile i8 %value, ptr %target, align 1
  %next = add i64 %index, 1
  br label %condition

exit:
  ret void
}
