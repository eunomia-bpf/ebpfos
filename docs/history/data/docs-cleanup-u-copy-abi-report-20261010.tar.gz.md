# docs-cleanup-u-copy-abi-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-u-copy-abi-report-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 8,192 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is docs cleanup u copy abi report 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Call-scoped lifetimes for compiler-owned scalar packets | **Pending WK.** Restores compilation: `show_stat` (33 packets, **384-byte** stack) and `event_trace_init_fields` (11, **80-byte**, 221 instructions). `perf_event_ksymbol` and `bpf_is_state_visited` still fail stack limits; follow-ups ended. | **256/256** generic mixed-width, sequential/nested-call outputs match separate four-vCPU native/BPF KVM; old pass fails the stack limit. Original-body execution unmeasured. |
- `original-report.md`: | Typed-object memory model | **0; candidate rejected as unsafe.** Allowed pointer field also admits scalar `7`; no new write/provenance contracts or current-task-only binding. | **64/64** valid `device_is_bound` outputs and **5/5** current-task KOperation + original inlined `task_prio` outputs match separate guests. Writes load-only; global BTF ambiguity remains open. [Combined verdicts](../../docs/idioms/kernel-writes.md). |
- `original-report.md`: `212020Z`: **13,893 compiled / 2,829 own-body admitted / 2,602 closure-complete**
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `original-report.md`: | Preserve complete-record copy ABI before address lowering | **1 restored in scoped stock KVM:** `copy_irq_alloc_info`, WK ready-checkpoint store regression. Frozen body rejects at instruction 22; corrected body admits (`processed 36 insns`). **Full WK delta pending.** Rebuild preparation and packet consumers. | **512/512** actual canonical-body outputs match separate four-vCPU native/BPF guests: copy and NULL-source clearing, all 72 bytes, source unchanged. No new write authority or memory representation. |
- `references.txt`: docs/lessons/scalar-argument-packet-lifetimes.md:7:On 2026-10-10 [5c2a8c44](https://github.com/eunomia-bpf/ebpfos/commit/5c2a8c44) replayed WK's frozen `001808Z` recipe for `show_stat`. Two exact-trip unrolls produced 33 scalar packets, each allocated at entry and retained until exit. Call-scoped LLVM lifetime markers restored emission, with maximum stack offset 384 bytes. The existing ABI suite passed. A 24-call/nested-call control that the old pass failed to emit matched 256 separate native/eBPF four-vCPU KVM results after the correction. Original `show_stat` admission and execution remained unmeasured. Evidence: [U report](../../
- `references.txt`: docs/lessons/separate-extractions-duplicate-state.md:9:Failed and corrected commands are in `results/u-percpu-retirement-20261010.tar.gz`; [the frozen U report](https://github.com/eunomia-bpf/ebpfos/blob/f187c14e/experiments/u-imports/STATUS.md) records seven host controls/1,436 checks and builds of both compiler consumers for the overall retirement step. Those totals do not establish stock admission, per-CPU section-base production or execution of these extracted functions. This lane did not rerun the control.
- `checks.json`: rule_table_row_count_unchanged=true

The extract contains 33 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-u-copy-abi-report-20261010.tar.gz.001.csv](docs-cleanup-u-copy-abi-report-20261010.tar.gz.001.csv).
