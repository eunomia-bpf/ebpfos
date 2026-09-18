; Focused stock-LLVM BPF reproducer for dynamic byte-fill pointer bounds.
; Both functions intentionally have identical control flow; only the pointer
; address space differs.  Volatile stores keep the loop visible to codegen.
target triple = "bpf"

define void @upstream_repro_llvm_fill_p0(ptr %destination, i64 %length) {
entry:
  br label %condition

condition:
  %index = phi i64 [ 0, %entry ], [ %next, %body ]
  %done = icmp uge i64 %index, %length
  br i1 %done, label %exit, label %body

body:
  %target = getelementptr i8, ptr %destination, i64 %index
  store volatile i8 0, ptr %target, align 1
  %next = add i64 %index, 1
  br label %condition

exit:
  ret void
}

define void @upstream_repro_llvm_fill_as1(ptr addrspace(1) %destination,
                                          i64 %length) {
entry:
  br label %condition

condition:
  %index = phi i64 [ 0, %entry ], [ %next, %body ]
  %done = icmp uge i64 %index, %length
  br i1 %done, label %exit, label %body

body:
  %target = getelementptr i8, ptr addrspace(1) %destination, i64 %index
  store volatile i8 0, ptr addrspace(1) %target, align 1
  %next = add i64 %index, 1
  br label %condition

exit:
  ret void
}
