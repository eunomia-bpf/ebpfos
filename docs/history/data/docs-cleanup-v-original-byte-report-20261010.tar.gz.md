# docs-cleanup-v-original-byte-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-v-original-byte-report-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: public results,
> mutable array reads (three affected WK rows; original baseline rejection and fixed execution),
> original byte export (baseline admission; dense-view candidate withheld, 1,112 host pairs only),
> chained tables,
> nested tables,
> scalar ABI,
> packed tables,
> private returns,
> packed diagnostic,
> frozen reads.
> Full report/rounds.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Lower checked products to modular/high-word multiplication; retain overflow flags | Pending WK: `adjust_scalar_min_max_vals` lowers ten intrinsics and emits 1,701 slots; exact baseline fails four `__multi3` calls | 4,096 separate native/BPF KVM pairs, zero differences/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
- `original-report.md`: | Inline bound public aggregates; retain exports/prototypes/write attribution | Pending WK: 36 failures; `bpf_mkobj_ops` / `make_bad_inode` emit 174 slots each; standalone aggregate exports remain unsupported | 4,096 separate native/BPF KVM pairs, zero differences/six words, nested returns/volatile writes; containing global admitted/38 processed; 18 host cases/1,024 native pairs |
- `original-report.md`: Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit). Seven repairs/four original losses; four drivers compile, admission pending.
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `references.txt`: docs/lessons/selected-constant-table-addresses.md:7:On 2026-10-10 [779078b2](https://github.com/eunomia-bpf/ebpfos/commit/779078b2) recorded an overflow differential control whose optimized switch formed constant-table reads through pointer selects. The existing table pass did not fold those reads, and the stock verifier rejected the address bounds. The failed attempt remains in `results/v-overflow-results-20261010.tar.gz`, `differential-corner/`, alongside the final control. The [frozen rule report](https://github.com/eunomia-bpf/ebpfos/blob/779078b2/experiments/v-verifier/WHOLE-IMAGE.md) explicitly leaves selected-pointer bounds o
- `references.txt`: docs/lessons/selected-constant-table-addresses.md:21:Leave the selected-address failure open in the [type-rule report](../../experiments/v-verifier/WHOLE-IMAGE.md). The complete-address argument lives in [the constant-table idiom](../idioms/constant-tables.md); the product pass is [constant_table_loads.cpp](../../tools/componentizer/idioms/constant_table_loads.cpp). Apply the faithful static-lowering requirement in [Design Verification](../design.md#verification), and label the repaired fixture's scope separately from this unresolved form.
- `checks.json`: rule_table_row_count_unchanged=true

The extract contains 35 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-v-original-byte-report-20261010.tar.gz.001.csv](docs-cleanup-v-original-byte-report-20261010.tar.gz.001.csv).
