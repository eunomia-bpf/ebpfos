# proto-mprotect-policy-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-mprotect-policy-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/extracted-global-definition.md](../../../docs/lessons/extracted-global-definition.md):

> The October14 PTE policy selection/CSV repeats lost storage binding during source cloning. Its first preflight copies formal-argument mappings into four versions but omits the existing `vmemmap_base` mapping. Removing the original global then leaves a load without a pointer operand; LLVM verification stops before KVM. Each clone now retains the same global binding, and erasure refuses remaining uses. The final separate native/BPF run matches2,806 originals/5,612 comparisons; no global is replaced by an invented source initializer. Raw `results/proto-mprotect-policy-20261014-preflight/` retains the invalid module construction, `-preflight-02/` the repaired emission and `-02/` the executions. Referenced storage bindings belong to the clone context as well as the selected arguments.

Recorded command/input/tool observations:

- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: !45 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-mprotect-policy-20261014-preflight/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-mprotect-policy-20261014-preflight/failure.log.gz`: RuntimeError: shape-2: Load operand must be a pointer.
- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: !58 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-mprotect-policy-20261014-preflight/ir-0.log.gz`: !58 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-mprotect-policy-20261014-preflight/shape-build.log.gz`: /workspaces/repository/results/proto-mprotect-policy-20261014-preflight/work/sources/mprotect-policy-loop-selection/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 33 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-mprotect-policy-20261014-preflight.tar.gz.001.csv](proto-mprotect-policy-20261014-preflight.tar.gz.001.csv).
