# proto-may-goto-live-20261015-08.tar.gz

Recorded 2026-10-10 from `results/proto-may-goto-live-20261015-08.tar.gz`. Run date 2026-10-15 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/may-goto-live-loops/analysis.md](../../../experiments/proto/archive/loops/may-goto-live-loops/analysis.md):

> `results/proto-may-goto-live-20261015-08/` retains both actual KVM guests,
> all selected source/compiled inputs, commands, raw verifier output, workload
> output and stress results, compressed. The adjacent CSVs are reconstructed by
> `report.py`. Native and instrumented workloads have identical output and
> counts: 596 `strnlen`, 2,854 `strcmp`, 7,118 `strlen`; all **10,568** result
> comparisons match. Instrumented calls perform 123,689 byte reads and 97,381
> taken back edges, at most 33 per invocation, with **zero exhaustion**.
> The fourth admitted candidate, `strncmp`, has zero workload calls.

Recorded command/input/tool observations:

- `proto-may-goto-live-20261015-08/ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !15, globals: !17, splitDebugInlining: false, nameTableKind: None)
- `proto-may-goto-live-20261015-08/ir.log.gz`: !122 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-may-goto-live-20261015-08/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-may-goto-live-20261015-08/shadow/kernel.log.gz`: [    1.485584] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-may-goto-live-20261015-08/shadow/kernel.log.gz`: [    1.499232] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-may-goto-live-20261015-08/shadow/kernel.log.gz`: [    1.513378] busybox (71) used greatest stack depth: 13352 bytes left
- `proto-may-goto-live-20261015-08/native/verifier.log.gz`: processed 281 insns (limit 1000000) max_states_per_insn 2 total_states 18 peak_states 18 mark_read 0
- `proto-may-goto-live-20261015-08/shadow-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-may-goto-live-20261015-08/shadow-serial.log.gz`: PROTO_RESULTS_END

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 63 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-may-goto-live-20261015-08.tar.gz.001.csv](proto-may-goto-live-20261015-08.tar.gz.001.csv).
