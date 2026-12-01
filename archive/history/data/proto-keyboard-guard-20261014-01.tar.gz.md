# proto-keyboard-guard-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-keyboard-guard-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/keyboard-word-index-guard/analysis.md](../../../experiments/proto/archive/native-abi/keyboard-word-index-guard/analysis.md):

> `results/proto-keyboard-guard-20261014-preflight/` retains successful
> preparation and the [0,4) analysis, no guest. The first full pair in
> `results/proto-keyboard-guard-20261014-01/` retains frozen C++/runner/headers,
> selected source and lowered bitcode/IR, objects, build commands, separate
> native/BPF KVM streams, native access oracle, verifier logs, cases and all
> records. Both guests and the first report pass without repair. Native and
> BPF executable sections match preflight; the scaled-guard control also
> matches the prior outer-only object in
> `results/proto-keyboard-select-20261014-02/`. The report confirms that the
> function IR differs only in the two existing comparison operands.

Recorded command/input/tool observations:

- `proto-keyboard-guard-20261014-01/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-keyboard-guard-20261014-01/ir-1.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-keyboard-guard-20261014-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-keyboard-guard-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-keyboard-guard-20261014-01/compiled/control.log.gz`: libbpf: prog 'shift_compute_entry': BPF program load failed: -E2BIG
- `proto-keyboard-guard-20261014-01/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-keyboard-guard-20261014-01/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-keyboard-guard-20261014-01/ir-1.log.gz`: !49 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-keyboard-guard-20261014-01/ir-2.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-keyboard-guard-20261014-01/ir-2.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-keyboard-guard-20261014-01/ir-2.log.gz`: !49 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 83 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-keyboard-guard-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-keyboard-guard-20261014-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-keyboard-guard-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-keyboard-guard-20261014-01.tar.gz.001.csv](proto-keyboard-guard-20261014-01.tar.gz.001.csv).
