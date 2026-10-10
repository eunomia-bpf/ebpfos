# docs-cleanup-p-asm-carry-batch-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-p-asm-carry-batch-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md):

> Execution-context/stack state remains P7/P8; verifier semantics/limits unchanged.
> All-eBPF boot/BusyBox untested.
> Full report/rounds.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Route missing typed CPU/storage contracts to U; retain other MC/recovery failures with P | **0.** All eight prior admissions remain blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | No instruction semantics changed; no new differential execution |
- `current-report.md`: | Route missing typed CPU/storage contracts to U; retain other MC/recovery failures with P | **0.** All eight prior admissions remain blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | No instruction semantics changed; no new differential execution |
- `original-report.md`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**.
- `original-report.md`: Its 58 GS compilation losses include eight previously admitted and five
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `references.txt`: docs/lessons/initialized-array-atomic-span.md:9:The scoped replay compiled 21 of 23 previously failed units. Three original bodies independently admitted: `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19) and `tsa_apply_mitigation` (41). Eighteen loads stopped at unresolved callees; two units still needed a pointer span. A sequential array-family differential matched 1,024 separate native/eBPF KVM pairs, including all bytes, surrounding guards and SF/ZF. Seven host controls passed. Evidence: [P batch](../../experiments/p-asm-files/BATCH.md), `results/p-bitword-20261010.tar.gz`. WK full-image attribution remained
- `references.txt`: docs/lessons/linked-mc-pcs.md:7:On 2026-10-10 [37b6cc4d](https://github.com/eunomia-bpf/ebpfos/commit/37b6cc4d) repaired linked-ELF branch decoding. The first native-register control failed; after virtual-PC evaluation and mapping the target executable section into the logical CFG, eleven host controls passed. The KVM family lifted selected cross-section JMPs from linked ELF extents and reported 1,024 separate native/eBPF pairs with zero differences. Raw controls are in `results/p-inert-ex-20261010.tar.gz`; [the configured test](../../tools/componentizer/plan/test_asm_configured_cfg.py) and [P batch](../../experiments/p-asm-files/BA
- `checks.json`: rule_table_row_count_unchanged=true

The extract contains 26 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-p-asm-carry-batch-20261010.tar.gz.001.csv](docs-cleanup-p-asm-carry-batch-20261010.tar.gz.001.csv).
