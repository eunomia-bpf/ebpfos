# proto-refcount-outlined-20261014-02

Recorded 2026-10-10 from `results/proto-refcount-outlined-20261014-02`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/refcount-outlined-tail/analysis.md](../../../experiments/proto/archive/loops/refcount-outlined-tail/analysis.md):

> `results/proto-refcount-outlined-20261014-02/` contains the first complete pair
> of separate KVM boots. Existing MC lowering reports `changed=1 unmapped=0`.
> The complete native source keeps its one volatile i32 load, one actual LOCK
> CMPXCHG32 site and conditional volatile i32 saturation store. Ptrace injects
> four-byte actor writes at a zero-instruction label and checks all 5,049
> expected operands. Its eight-byte POKE preserves the neighboring four bytes,
> including at the count address aligned only to four bytes. All original final
> 1,024-byte images and Boolean results match the observed native clone and the
> independent model. The clone retains the actual source loads/stores/exchange.

Recorded command/input/tool observations:

- `proto-refcount-outlined-20261014-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-refcount-outlined-20261014-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-refcount-outlined-20261014-02/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-refcount-outlined-20261014-02/report.log.gz`: {"compiled_comparisons": 1620, "coverage": {"compiled_variant16_events": 25419, "compiled_variant16_pending": 162, "compiled_variant16_pending_max": 1, "compiled_variant1_events": 25419, "compiled_variant1_pending": 4563, "compiled_variant1_pending_max": 31, "compiled_variant2_events": 25419, "compiled_variant2_pending": 4563, "compiled_variant2_pending_max": 31, "native_attempts": 5049, "native_backedges": 4563, "native_events": 25419, "native_failed_observation_changes_sign": 1716, "native_failed_observation_zero": 135, "native_failed_zero_exits": 135, "native_four_only_aligned_cases": 180, "native_initial_zero_exits": 54, "native
- `proto-refcount-outlined-20261014-02/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-refcount-outlined-20261014-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-refcount-outlined-20261014-02/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-refcount-outlined-20261014-02/ir-16.log.gz`: !51 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-refcount-outlined-20261014-02/compiled/2-verifier.log.gz`: processed 754 insns (limit 1000000) max_states_per_insn 1 total_states 61 peak_states 61 mark_read 0
- `proto-refcount-outlined-20261014-02/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-refcount-outlined-20261014-02/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 95 regular files and read 58 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-refcount-outlined-20261014-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-refcount-outlined-20261014-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-refcount-outlined-20261014-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-refcount-outlined-20261014-02/compiled/pending.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-refcount-outlined-20261014-02.001.csv](proto-refcount-outlined-20261014-02.001.csv).
