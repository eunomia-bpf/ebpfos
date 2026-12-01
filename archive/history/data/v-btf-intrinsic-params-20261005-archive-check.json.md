# v-btf-intrinsic-params-20261005-archive-check.json

Recorded 2026-10-10 from `results/v-btf-intrinsic-params-20261005-archive-check.json`. Run date 2026-10-05 (name); workstream V; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The completed archive is **388,060,465 bytes**, SHA-256
> `70e7a7a7c4e4bfcac1befb6da5cf70fc534a780baba5adfcc2d270a880a6364b`. All **66,648** archived files match
> source hashes and gzip CRC verification passes. Expanded results and the
> owned `.build/v-btf-intrinsic-params` root were removed after verification;
> `results/v-btf-intrinsic-params-20261005-archive-check.json` records cleanup.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-btf-intrinsic-params-20261005-archive-check.json:artifact-counts`: regular_files=1
- `v-btf-intrinsic-params-20261005-archive-check.json:artifact-counts`: member_bytes=331

The extract contains 11 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-btf-intrinsic-params-20261005-archive-check.json.001.csv](v-btf-intrinsic-params-20261005-archive-check.json.001.csv).
