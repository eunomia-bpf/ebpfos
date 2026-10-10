# v-f696-standard-merged-audit-20261004.tar.gz

Recorded 2026-10-10 from `results/v-f696-standard-merged-audit-20261004.tar.gz`. Run date 2026-10-04 (name); lane V; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw ordinary and retry objects, coverage, and guest logs are in
> `results/m2-canonical-f696-20261004/standard-b691/` and
> `results/v-f696-native-address-full-20261004/`; the focused eight-function
> trial is `results/v-f696-extern-eight-20261004/`. The audit rows are under
> each V run's `audit/` directory and
> `results/v-f696-standard-merged-audit-20261004/`. One guest printk interleaved
> with a verifier terminal line; `audit.py` now records that raw-log limitation
> instead of inventing an error. The baseline has 29 scalar dereferences and
> four finite-map range errors among its 33 invalid accesses. Its 34 pointer
> rejections include native read-only writes, unbounded map arithmetic,
> pointer bitwise operations, and loop rejections. Those require different
> typed live-state or effect bindings; casting scalars, widening a diagnostic
> map, or changing verifier semantics would not repair them.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-f696-standard-merged-audit-20261004/failures.tsv`: rows=145
- `v-f696-standard-merged-audit-20261004/counts.tsv`: rows=63
- `v-f696-standard-merged-audit-20261004.tar.gz:artifact-counts`: regular_files=2
- `v-f696-standard-merged-audit-20261004.tar.gz:artifact-counts`: member_bytes=16423

The extract contains 1,003 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-f696-standard-merged-audit-20261004/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-f696-standard-merged-audit-20261004.tar.gz.001.csv](v-f696-standard-merged-audit-20261004.tar.gz.001.csv).
