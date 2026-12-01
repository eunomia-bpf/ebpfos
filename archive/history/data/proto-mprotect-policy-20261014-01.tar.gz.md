# proto-mprotect-policy-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-mprotect-policy-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/separate-extractions-duplicate-state.md](../../../docs/lessons/separate-extractions-duplicate-state.md):

> The October14 PTE policy selection/CSV reaches the same duplicate-definition failure at native diagnostic linking. Explicit canonical selection now retains the real `vmemmap_base` definition, while the reused controller also defines it; `results/proto-mprotect-policy-20261014-01/` stops before KVM with multiple definitions. Making the controller declaration-only retains one actual source object, whose private fixture value is set before the original call. Final `-02/` separately executes2,806 native cases and5,612 compiled comparisons with matching results/read histories. This fixes diagnostic ownership of a definition, not live kernel global authority or source sharing between components.

Recorded command/input/tool observations:

- `proto-mprotect-policy-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-mprotect-policy-20261014-01/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-mprotect-policy-20261014-01/ir-1.log.gz`: !45 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-mprotect-policy-20261014-01/control-build.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `proto-mprotect-policy-20261014-01/failure.log.gz`: RuntimeError: control-build: /usr/bin/ld: /workspaces/repository/results/proto-mprotect-policy-20261014-01/work/native.o:(.data..ro_after_init+0x0): multiple definition of `vmemmap_base'; /tmp/control-6b3f56.o:(.bss+0x0): first defined here
- `proto-mprotect-policy-20261014-01/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-mprotect-policy-20261014-01/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-mprotect-policy-20261014-01/ir-2.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-mprotect-policy-20261014-01/ir-2.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-mprotect-policy-20261014-01/ir-2.log.gz`: !58 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 49 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-mprotect-policy-20261014-01.tar.gz.001.csv](proto-mprotect-policy-20261014-01.tar.gz.001.csv).
