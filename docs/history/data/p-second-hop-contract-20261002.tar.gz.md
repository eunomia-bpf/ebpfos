# p-second-hop-contract-20261002.tar.gz

Recorded 2026-10-10 from `results/p-second-hop-contract-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 921,600 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/contract-types/second-hop.md](../../../docs/history/retired-experiments/p-planner/contract-types/second-hop.md):

> Only these new evidence fields and the top-level validation description
> differ from the prior contract. Eight committed planner tables, including
> boundary and 337-candidate coverage, compare byte-for-byte. This was a
> static rerun; no guest execution or verifier admission is claimed.
> Raw reports and regenerated output are under
> `results/p-second-hop-contract-20261002/`; the planner log is
> `results/p-second-hop-contract-20261002-plan.log`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-second-hop-contract-20261002/raw/discovery.tsv`: rows=23084
- `p-second-hop-contract-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-second-hop-contract-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-second-hop-contract-20261002/generated/boundary-summary.tsv`: rows=4
- `p-second-hop-contract-20261002.tar.gz:artifact-counts`: regular_files=930
- `p-second-hop-contract-20261002.tar.gz:artifact-counts`: member_bytes=8790530

The extract contains 16,877 observation/field/table rows from 26 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 930 regular files and read 930 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-second-hop-contract-20261002/raw/import-types/layouts/nested-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-second-hop-contract-20261002/raw/import-types/layouts/nested-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-second-hop-contract-20261002/raw/import-types/layouts/import-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-second-hop-contract-20261002/raw/import-types/layouts/callback-target-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-second-hop-contract-20261002/raw/import-types/layouts/nested-image-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-second-hop-contract-20261002/raw/import-types/layouts/second-hop/missing-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-second-hop-contract-20261002/raw/import-types/layouts/second-hop/second-hop-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-second-hop-contract-20261002/raw/import-types/layouts/second-hop/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-second-hop-contract-20261002.tar.gz.001.csv](p-second-hop-contract-20261002.tar.gz.001.csv), [p-second-hop-contract-20261002.tar.gz.002.csv](p-second-hop-contract-20261002.tar.gz.002.csv).
