# p-addsub-kop-20261009.tar.gz

Recorded 2026-10-10 from `results/p-addsub-kop-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 3,428,352 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p addsub kop 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-addsub-kop-20261009/baseline-control.log`: FAIL: test_lock_addsub_descriptor_keeps_wrapped_flags_and_operands (__main__.InlineConstraints.test_lock_addsub_descriptor_keeps_wrapped_flags_and_operands)
- `p-addsub-kop-20261009/baseline-control.log`: AssertionError: 'lock;' unexpectedly found in '; ModuleID = \'/tmp/tmpmdu7x3cz/input.ll\'\nsource_filename = "/tmp/tmpmdu7x3cz/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i8 @update(ptr %p, i32 %delta) local_unnamed_addr {\n  %r = tail call i8 asm sideeffect "lock; addl $2,$0", "=*m,={@ccs},r,*m,~{memory},~{flags}"(ptr elementtype(i32) %p, i32 %delta, ptr elementtype(i32) %p) #0\n  ret i8 %r\n}\n\nattributes #0 = { nounwind }\n\n!ebpfos.koperation.bindings = !{!0}\n\n!0 = !{!"atomic32", i32 101}\n'
- `p-addsub-kop-20261009/baseline-control.log`: FAILED (failures=1)
- `p-addsub-kop-20261009/wk-plugin-control.log`: FAIL: test_lock_addsub_descriptor_keeps_wrapped_flags_and_operands (__main__.InlineConstraints.test_lock_addsub_descriptor_keeps_wrapped_flags_and_operands)
- `p-addsub-kop-20261009/wk-plugin-control.log`: AssertionError: 'lock;' unexpectedly found in '; ModuleID = \'/tmp/tmptwu9q3w9/input.ll\'\nsource_filename = "/tmp/tmptwu9q3w9/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i8 @update(ptr %p, i32 %delta) local_unnamed_addr {\n  %r = tail call i8 asm sideeffect "lock; addl $2,$0", "=*m,={@ccs},r,*m,~{memory},~{flags}"(ptr elementtype(i32) %p, i32 %delta, ptr elementtype(i32) %p) #0\n  ret i8 %r\n}\n\nattributes #0 = { nounwind }\n\n!ebpfos.koperation.bindings = !{!0}\n\n!0 = !{!"atomic32", i32 101}\n'
- `p-addsub-kop-20261009/wk-plugin-control.log`: FAILED (failures=1)

The extract contains 32,137 observation/field/table rows from 19 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 843 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-addsub-kop-20261009.tar.gz.001.csv](p-addsub-kop-20261009.tar.gz.001.csv), [p-addsub-kop-20261009.tar.gz.002.csv](p-addsub-kop-20261009.tar.gz.002.csv), [p-addsub-kop-20261009.tar.gz.003.csv](p-addsub-kop-20261009.tar.gz.003.csv), [p-addsub-kop-20261009.tar.gz.004.csv](p-addsub-kop-20261009.tar.gz.004.csv).
