# docs-cleanup-v-record-field-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-v-record-field-report-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 8,192 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is docs cleanup v record field report 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Mutable record fields at constant source addresses; non-power-of-two strides require no-wrap bounds | Pending WK: two core offset failures (`ktime_get_ntp_seconds`, `ntp_tick_length`), both 7→4 slots; NTP independently admits in focused check | Varied updates: 4,096 KVM pairs, zero differences/six words; two exports independently verified, 266 processed. Original NTP: 4,096 matching pairs, zero-initialized field only; baseline rejects its unbounded offset. Host: 5,200 pairs/100 updates; wrapped 24-byte stride counterexample retained |
- `original-report.md`: | Finite mutable-array reads at source constant addresses; preserve storage/updates | Pending: three offset failures (`cachemode2protval`, Intel/Zhaoxin event maps); original cache-mode global admits, 9→46 slots | Cache mode: 4,096 pairs/eight valid inputs, zero differences/six words; 50 processed. Exact baseline rejects its unbounded offset. Host: 352 mutable-update/wrapped-address pairs; eleven exclusions |
- `original-report.md`: Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit).
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `references.txt`: docs/lessons/selected-constant-table-addresses.md:7:On 2026-10-10 [779078b2](https://github.com/eunomia-bpf/ebpfos/commit/779078b2) recorded an overflow differential control whose optimized switch formed constant-table reads through pointer selects. The existing table pass did not fold those reads, and the stock verifier rejected the address bounds. The failed attempt remains in `results/v-overflow-results-20261010.tar.gz`, `differential-corner/`, alongside the final control. The [frozen rule report](https://github.com/eunomia-bpf/ebpfos/blob/779078b2/experiments/v-verifier/WHOLE-IMAGE.md) explicitly leaves selected-pointer bounds o
- `references.txt`: docs/lessons/selected-constant-table-addresses.md:21:Leave the selected-address failure open in the [type-rule report](../../experiments/v-verifier/WHOLE-IMAGE.md). The complete-address argument lives in [the constant-table idiom](../idioms/constant-tables.md); the product pass is [constant_table_loads.cpp](../../tools/componentizer/idioms/constant_table_loads.cpp). Apply the faithful static-lowering requirement in [Design Verification](../design.md#verification), and label the repaired fixture's scope separately from this unresolved form.
- `checks.json`: rule_table_row_count_unchanged=true

The extract contains 43 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-v-record-field-report-20261010.tar.gz.001.csv](docs-cleanup-v-record-field-report-20261010.tar.gz.001.csv).
