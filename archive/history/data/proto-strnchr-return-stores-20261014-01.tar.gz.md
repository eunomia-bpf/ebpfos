# proto-strnchr-return-stores-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-strnchr-return-stores-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/strnchr-return-spill-stores/analysis.md](../../../experiments/proto/archive/loops/strnchr-return-spill-stores/analysis.md):

> `results/proto-strnchr-return-stores-20261014-preflight/` retains successful
> source extraction, transformation and emission for every form, no KVM.
> Before the final build, eligibility is narrowed to exclude definitions in
> publication blocks; this source has none. All emitted native `.text` and
> BPF `.text`/`syscall` sections match the preparation byte for byte.
> `results/proto-strnchr-return-stores-20261014-01/` retains the final frozen
> sources, generic-cut dependency, selected source bitcode/IR, BPF/native
> objects, commands, separate KVM serial output, native read oracle, raw
> verifier logs, cases and all returned records. Both first guest runs and
> the first report pass; no source execution or report failure is omitted.
> Raw outputs are compressed; `.gz.gz` payloads need two decompressions.

Recorded command/input/tool observations:

- `proto-strnchr-return-stores-20261014-01/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-strnchr-return-stores-20261014-01/ir-1.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-strnchr-return-stores-20261014-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-strnchr-return-stores-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-strnchr-return-stores-20261014-01/compiled/control.log.gz`: libbpf: prog 'search_entry': BPF program load failed: -E2BIG
- `proto-strnchr-return-stores-20261014-01/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-strnchr-return-stores-20261014-01/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-strnchr-return-stores-20261014-01/ir-1.log.gz`: !48 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-strnchr-return-stores-20261014-01/ir-2.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-strnchr-return-stores-20261014-01/ir-2.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-strnchr-return-stores-20261014-01/ir-2.log.gz`: !48 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 53 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-strnchr-return-stores-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-strnchr-return-stores-20261014-01.tar.gz.001.csv](proto-strnchr-return-stores-20261014-01.tar.gz.001.csv).
