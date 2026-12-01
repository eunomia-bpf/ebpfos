# p-cmov-access-20261011

Recorded 2026-10-10 from `results/p-cmov-access-20261011`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p cmov access 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-cmov-access-20261011/baseline-controls.log`: FAIL: test_false_memory_predicate_keeps_the_source_access (__main__.CmovAccess.test_false_memory_predicate_keeps_the_source_access) (bits=16)
- `p-cmov-access-20261011/baseline-controls.log`: AssertionError: 'load volatile i16' not found in '; ModuleID = \'/tmp/tmptembxcq8/input.ll\'\nsource_filename = "/tmp/tmptembxcq8/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\n; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(none)\ndefine i64 @probe(ptr nocapture readnone %p, i64 returned %old) local_unnamed_addr #0 {\n  ret i64 %old\n}\n\nattributes #0 = { mustprogress nofree norecurse nosync nounwind willreturn memory(none) }\n'
- `p-cmov-access-20261011/baseline-controls.log`: FAIL: test_false_memory_predicate_keeps_the_source_access (__main__.CmovAccess.test_false_memory_predicate_keeps_the_source_access) (bits=32)
- `p-cmov-access-20261011/initial-baseline-controls.log`: AssertionError: 0 != 1
- `p-cmov-access-20261011/initial-baseline-controls.log`: FAIL: test_true_and_side_effecting_forms_keep_one_access (__main__.CmovAccess.test_true_and_side_effecting_forms_keep_one_access) (predicate='false', qualifier='')
- `p-cmov-access-20261011/initial-baseline-controls.log`: FAILED (failures=5)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 103 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-cmov-access-20261011.001.csv](p-cmov-access-20261011.001.csv).
