# docs-cleanup-v-immutable-field-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-v-immutable-field-report-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/WHOLE-IMAGE.md](../../../experiments/v-verifier/WHOLE-IMAGE.md):

> Raw: public,
> immutable fields,
> record fields,
> mutable reads,
> bytes (baseline admitted; dense-view withheld/1,112 host-only pairs),
> chained,
> nested,
> scalar ABI,
> packed,
> private returns,
> packed diagnostic,
> frozen.
> Full report/rounds.
> Preservation audit.
> Cleanup CSV.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Exact immutable scalar fields in mixed/padded records; shared row-offset proof | Pending WK: one offset failure (`intel_pt_validate_hw_cap`); three reads folded, focused global admits (46→153 slots in the diagnostic pipeline) | Varied capability words: 4,096 matching KVM pairs/all 18 descriptors/both returns; global independently verified, 2,348 processed. Original: 4,096 matches, zero-initialized words only; baseline rejects unbounded offset. Host: 61 pairs/five exclusions; six existing table tests pass |
- `original-report.md`: | Mutable record fields/constant source addresses; non-power-of-two strides: no-wrap bounds |  two offset failures (`ktime_get_ntp_seconds`, `ntp_tick_length`), 7→4 slots each; focused NTP independent admission | Updates: 4,096 pairs match/six words; two exports independently verified, 266 processed. Original NTP: 4,096 matching pairs/zero-initialized field only; baseline rejects unbounded offset. Host: 5,200 pairs/100 updates; wrapped 24-byte stride counterexample retained |
- `original-report.md`: Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit).
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `cleanup-counts.csv`: rows=5
- `docs-cleanup-v-immutable-field-report-20261010.tar.gz:artifact-counts`: regular_files=5
- `docs-cleanup-v-immutable-field-report-20261010.tar.gz:artifact-counts`: member_bytes=19491

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [docs-cleanup-v-immutable-field-report-20261010.tar.gz.001.csv](docs-cleanup-v-immutable-field-report-20261010.tar.gz.001.csv).
