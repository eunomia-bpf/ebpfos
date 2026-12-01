# proto-folio-pte-source-bound-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-folio-pte-source-bound-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/folio-pte-source-bound/README.md](../../../experiments/proto/archive/loops/folio-pte-source-bound/README.md):

> Analysis, measurements, coverage,
> comparisons, native controls, attempts.
> Compressed raw: `results/proto-folio-pte-source-bound-20261012-01/` through
> `-03/`. First, the observer incorrectly passes a map address to a scalar
> parameter, stopping all loads before loop checking. The repaired run executes
> both accepted forms. The final guest retries only the negative objects with
> compact logs; it executes no source code.

Recorded command/input/tool observations:

- `proto-folio-pte-source-bound-20261012-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-folio-pte-source-bound-20261012-01/ir-16.log.gz`: !44 = distinct !DICompileUnit(language: DW_LANG_C11, file: !45, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-folio-pte-source-bound-20261012-01/ir-16.log.gz`: !51 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-folio-pte-source-bound-20261012-01/ir-16.log.gz`: !401 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !402}
- `proto-folio-pte-source-bound-20261012-01/ir-16.log.gz`: !1202 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1203}
- `proto-folio-pte-source-bound-20261012-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-folio-pte-source-bound-20261012-01/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-folio-pte-source-bound-20261012-01/ir-16.log.gz`: !47 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-folio-pte-source-bound-20261012-01/native/kernel.log.gz`: [    1.470718] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-folio-pte-source-bound-20261012-01/native/kernel.log.gz`: [    1.486903] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-folio-pte-source-bound-20261012-01/native/kernel.log.gz`: [    1.503589] busybox (72) used greatest stack depth: 13000 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 77 regular files and read 46 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-folio-pte-source-bound-20261012-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-folio-pte-source-bound-20261012-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-folio-pte-source-bound-20261012-01.tar.gz.001.csv](proto-folio-pte-source-bound-20261012-01.tar.gz.001.csv).
