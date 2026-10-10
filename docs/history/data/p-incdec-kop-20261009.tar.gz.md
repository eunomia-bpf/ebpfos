# p-incdec-kop-20261009.tar.gz

Recorded 2026-10-10 from `results/p-incdec-kop-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 2,887,680 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p incdec kop 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-incdec-kop-20261009/baseline-control.log`: FAIL: test_lock_incdec_descriptor_keeps_scalar_flags_and_clobbers (__main__.InlineConstraints.test_lock_incdec_descriptor_keeps_scalar_flags_and_clobbers)
- `p-incdec-kop-20261009/baseline-control.log`: AssertionError: 'lock;' unexpectedly found in '; ModuleID = \'/tmp/tmpq7x7mzpy/input.ll\'\nsource_filename = "/tmp/tmpq7x7mzpy/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i8 @update(ptr %p) local_unnamed_addr {\n  %r = tail call i8 asm sideeffect "lock; incl $0", "=*m,={@ccs},*m,~{memory},~{flags}"(ptr elementtype(i32) %p, ptr elementtype(i32) %p) #0\n  ret i8 %r\n}\n\nattributes #0 = { nounwind }\n\n!ebpfos.koperation.bindings = !{!0}\n\n!0 = !{!"atomic32", i32 101}\n'
- `p-incdec-kop-20261009/baseline-control.log`: FAILED (failures=1)
- `p-incdec-kop-20261009/stale-assertions.log`: FAIL: test_lock_incdec_descriptor_keeps_scalar_flags_and_clobbers (__main__.InlineConstraints.test_lock_incdec_descriptor_keeps_scalar_flags_and_clobbers)
- `p-incdec-kop-20261009/stale-assertions.log`: AssertionError: 'icmp slt' not found in '; ModuleID = \'/tmp/tmpwn55s67i/input.ll\'\nsource_filename = "/tmp/tmpwn55s67i/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i8 @update(ptr %p) local_unnamed_addr {\n  tail call void asm sideeffect "", "~{memory}"() #0\n  %1 = tail call { i32, ptr, i32, i32 } asm sideeffect ".byte 0xb7,0x34,0x50,0x06,0x00,0x00,0x00,0x00\\0A.byte 0x85,0x40,0x00,0x00,0x65,0x00,0x00,0x00\\0A# $1 $2 $3", "={r0},={r1},={r2},={r3},1,2,3,~{r4},~{r5},~{memory}"(ptr %p, i32 0, i32 0) #0, !ebpfos.koperation.func !1, !ebpfos.asm.preserves-df !2\n  %2 = extra
- `p-incdec-kop-20261009/stale-assertions.log`: FAILED (failures=2)

The extract contains 33,702 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 839 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-incdec-kop-20261009.tar.gz.001.csv](p-incdec-kop-20261009.tar.gz.001.csv), [p-incdec-kop-20261009.tar.gz.002.csv](p-incdec-kop-20261009.tar.gz.002.csv), [p-incdec-kop-20261009.tar.gz.003.csv](p-incdec-kop-20261009.tar.gz.003.csv), [p-incdec-kop-20261009.tar.gz.004.csv](p-incdec-kop-20261009.tar.gz.004.csv).
