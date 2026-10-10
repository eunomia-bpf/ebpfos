# p-callback-contract-20261002.tar.gz

Recorded 2026-10-10 from `results/p-callback-contract-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 663,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/contract-types/callback-targets.md](../../../docs/history/retired-experiments/p-planner/contract-types/callback-targets.md):

> The full four-target rerun screened 337 candidates. Its cut, coverage, and
> BTF tables are byte-identical to the previous run. Removing the new target
> evidence and the updated validation description makes the entire generated
> contract structurally identical to the previous one. The emitted contract is
> `experiments/p-planner/contract.yaml`; raw audit and run output are under
> `results/p-callback-contract-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-callback-contract-20261002/raw/discovery.tsv`: rows=23084
- `p-callback-contract-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-callback-contract-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-callback-contract-20261002/generated/boundary-summary.tsv`: rows=4
- `p-callback-contract-20261002.tar.gz:artifact-counts`: regular_files=239
- `p-callback-contract-20261002.tar.gz:artifact-counts`: member_bytes=7155753

The extract contains 13,699 observation/field/table rows from 22 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 239 regular files and read 239 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-callback-contract-20261002/raw/import-types/layouts/nested-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-callback-contract-20261002/raw/import-types/layouts/nested-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-callback-contract-20261002/raw/import-types/layouts/import-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-callback-contract-20261002/raw/import-types/layouts/callback-target-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-callback-contract-20261002/raw/import-types/layouts/nested-image-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-callback-contract-20261002/raw/import-types/layouts/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-callback-contract-20261002/raw/import-types/layouts/typedef-member-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-callback-contract-20261002/raw/import-types/import-dwarf-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review

13 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-callback-contract-20261002.tar.gz.001.csv](p-callback-contract-20261002.tar.gz.001.csv), [p-callback-contract-20261002.tar.gz.002.csv](p-callback-contract-20261002.tar.gz.002.csv), [p-callback-contract-20261002.tar.gz.header-audit.csv](p-callback-contract-20261002.tar.gz.header-audit.csv).
