# p-goto-results-20261011.tar.gz

Recorded 2026-10-10 from `results/p-goto-results-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p goto results 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-goto-results-20261011/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-goto-results-20261011/assembly-report.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-goto-results-20261011/admission-verifier.log`: processed 345 insns (limit 1000000) max_states_per_insn 2 total_states 24 peak_states 24 mark_read 0
- `p-goto-results-20261011/host-final.log`: FAIL: test_asm_goto_binds_cfg_and_preserves_duplicate_successor_edges (tools.componentizer.plan.test_asm_inline_constraints.InlineConstraints.test_asm_goto_binds_cfg_and_preserves_duplicate_successor_edges)
- `p-goto-results-20261011/host-final.log`: AssertionError: 'callbr' not found in '; ModuleID = \'/tmp/tmpw0n8zncp/input.ll\'\nsource_filename = "/tmp/tmpw0n8zncp/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\n; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(none)\ndefine noundef i32 @control() local_unnamed_addr #0 {\ncommon.ret:\n  ret i32 1\n}\n\nattributes #0 = { mustprogress nofree norecurse nosync nounwind willreturn memory(none) }\n'
- `p-goto-results-20261011/host-final.log`: FAILED (failures=1)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 38 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-goto-results-20261011.tar.gz.001.csv](p-goto-results-20261011.tar.gz.001.csv).
