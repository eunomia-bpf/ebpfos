# docs-cleanup-v-record-field-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-v-record-field-report-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is docs cleanup v record field report 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Mutable record fields at constant source addresses; non-power-of-two strides require no-wrap bounds | Pending WK: two core offset failures (`ktime_get_ntp_seconds`, `ntp_tick_length`), both 7→4 slots; NTP independently admits in focused check | Varied updates: 4,096 KVM pairs, zero differences/six words; two exports independently verified, 266 processed. Original NTP: 4,096 matching pairs, zero-initialized field only; baseline rejects its unbounded offset. Host: 5,200 pairs/100 updates; wrapped 24-byte stride counterexample retained |
- `original-report.md`: | Finite mutable-array reads at source constant addresses; preserve storage/updates | Pending: three offset failures (`cachemode2protval`, Intel/Zhaoxin event maps); original cache-mode global admits, 9→46 slots | Cache mode: 4,096 pairs/eight valid inputs, zero differences/six words; 50 processed. Exact baseline rejects its unbounded offset. Host: 352 mutable-update/wrapped-address pairs; eleven exclusions |
- `original-report.md`: Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit).
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `checks.json`: rule_table_row_count_unchanged=true
- `docs-cleanup-v-record-field-report-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-v-record-field-report-20261010.tar.gz:artifact-counts`: member_bytes=14769

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-v-record-field-report-20261010.tar.gz.001.csv](docs-cleanup-v-record-field-report-20261010.tar.gz.001.csv).
