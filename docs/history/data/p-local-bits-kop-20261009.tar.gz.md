# p-local-bits-kop-20261009.tar.gz

Recorded 2026-10-10 from `results/p-local-bits-kop-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 3,010,560 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p local bits kop 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-local-bits-kop-20261009/baseline-control.log`: FAIL: test_shared_void_bit64_uses_unlocked_recipes_only (__main__.InlineConstraints.test_shared_void_bit64_uses_unlocked_recipes_only)
- `p-local-bits-kop-20261009/baseline-control.log`: AssertionError: 'asm sideeffect "btsq' unexpectedly found in '; ModuleID = \'/tmp/tmproohto9n/input.ll\'\nsource_filename = "/tmp/tmproohto9n/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine void @update(ptr %memory, i64 %index) local_unnamed_addr {\n  tail call void asm sideeffect "btsq $1,$0", "=*m,r,*m,~{memory},~{flags}"(ptr elementtype(i64) %memory, i64 %index, ptr elementtype(i64) %memory) #0\n  ret void\n}\n\nattributes #0 = { nounwind }\n\n!ebpfos.koperation.bindings = !{!0}\n\n!0 = !{!"bit64", i32 101}\n'
- `p-local-bits-kop-20261009/baseline-control.log`: FAILED (failures=1)
- `p-local-bits-kop-20261009/wk-plugin-control.log`: FAIL: test_shared_void_bit64_uses_unlocked_recipes_only (__main__.InlineConstraints.test_shared_void_bit64_uses_unlocked_recipes_only)
- `p-local-bits-kop-20261009/wk-plugin-control.log`: AssertionError: 'asm sideeffect "btsq' unexpectedly found in '; ModuleID = \'/tmp/tmpktr7i1ku/input.ll\'\nsource_filename = "/tmp/tmpktr7i1ku/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine void @update(ptr %memory, i64 %index) local_unnamed_addr {\n  tail call void asm sideeffect "btsq $1,$0", "=*m,r,*m,~{memory},~{flags}"(ptr elementtype(i64) %memory, i64 %index, ptr elementtype(i64) %memory) #0\n  ret void\n}\n\nattributes #0 = { nounwind }\n\n!ebpfos.koperation.bindings = !{!0}\n\n!0 = !{!"bit64", i32 101}\n'
- `p-local-bits-kop-20261009/wk-plugin-control.log`: FAILED (failures=1)

The extract contains 20,561 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 836 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-local-bits-kop-20261009.tar.gz.001.csv](p-local-bits-kop-20261009.tar.gz.001.csv), [p-local-bits-kop-20261009.tar.gz.002.csv](p-local-bits-kop-20261009.tar.gz.002.csv), [p-local-bits-kop-20261009.tar.gz.003.csv](p-local-bits-kop-20261009.tar.gz.003.csv).
