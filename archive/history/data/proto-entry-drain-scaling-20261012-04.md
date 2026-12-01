# proto-entry-drain-scaling-20261012-04

Recorded 2026-10-10 from `results/proto-entry-drain-scaling-20261012-04`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto entry drain scaling 20261012 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-entry-drain-scaling-20261012-04/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-entry-drain-scaling-20261012-04/bpf-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !31, globals: !34, splitDebugInlining: false, nameTableKind: None)
- `proto-entry-drain-scaling-20261012-04/bpf-ir.log.gz`: !96 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-entry-drain-scaling-20261012-04/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-entry-drain-scaling-20261012-04/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `proto-entry-drain-scaling-20261012-04/bpf-ir.log.gz`: !83 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !75, file: !6, line: 23, baseType: !33, size: 32, offset: 320)
- `proto-entry-drain-scaling-20261012-04/bpf-ir.log.gz`: !85 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !44, file: !22, line: 15, baseType: !33, size: 32, offset: 49664)
- `proto-entry-drain-scaling-20261012-04/bpf-ir.log.gz`: !196 = !DILocalVariable(name: "error", scope: !186, file: !98, line: 45, type: !33)
- `proto-entry-drain-scaling-20261012-04/compiled/verifier-2.log.gz`: processed 53431 insns (limit 1000000) max_states_per_insn 12 total_states 2276 peak_states 208 mark_read 0
- `proto-entry-drain-scaling-20261012-04/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-entry-drain-scaling-20261012-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 57 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-entry-drain-scaling-20261012-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-04/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-04/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-04/native/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-04/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-04/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-entry-drain-scaling-20261012-04.001.csv](proto-entry-drain-scaling-20261012-04.001.csv).
