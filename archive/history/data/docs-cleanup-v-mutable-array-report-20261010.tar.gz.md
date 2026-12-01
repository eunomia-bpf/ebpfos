# docs-cleanup-v-mutable-array-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-v-mutable-array-report-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: public,
> record fields (`summary.json`, `wk-affected.json`, `differential-{baseline,fixed,control}/`, `core-codegen/`, `host/`),
> mutable reads,
> byte export (baseline admitted; dense-view withheld, 1,112 host pairs only),
> chained,
> nested,
> scalar ABI,
> packed,
> private returns,
> packed diagnostic,
> frozen.
> Full report/rounds.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Branch mutable integer-array reads to actual constant-address loads; retain shared storage and updates | Pending WK: three offset failures (`cachemode2protval`, Intel/Zhaoxin event maps); original cache-mode body now independently admitted, 9→46 slots | Original cache mode: 4,096 separate native/BPF KVM pairs, all eight valid inputs, zero differences/six words; 50 processed. Exact baseline rejects its unbounded offset. Host: 352 pairs with mutable updates/wrapped addresses; eleven exclusions |
- `original-report.md`: | Checked products: modular/high-word multiplication with overflow flags | Pending: `adjust_scalar_min_max_vals` lowers ten intrinsics; emits 1,701 slots; exact baseline fails four `__multi3` calls | 4,096 pairs, zero differences/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
- `original-report.md`: Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit). Seven repairs/four original losses; four drivers compile, admission pending.
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `checks.json`: rule_table_row_count_unchanged=true
- `docs-cleanup-v-mutable-array-report-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-v-mutable-array-report-20261010.tar.gz:artifact-counts`: member_bytes=14324

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-v-mutable-array-report-20261010.tar.gz.001.csv](docs-cleanup-v-mutable-array-report-20261010.tar.gz.001.csv).
