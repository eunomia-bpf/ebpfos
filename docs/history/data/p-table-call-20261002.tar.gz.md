# p-table-call-20261002.tar.gz

Recorded 2026-10-10 from `results/p-table-call-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 1,789,952 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/entry-table-call.md](../../../experiments/p-planner/entry-table-call.md):

> Only these call-argument fields differ from the prior contract. Eight
> committed planner tables, including the boundary and 337-candidate coverage
> tables, compare byte-for-byte. The Clang 18.1.3 replayed inventory and IR,
> per-call comparison, BTF probe output and regenerated contract are under
> `results/p-table-call-20261002/`.

Recorded command/input/tool observations:

- `p-table-call-20261002/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-table-call-20261002/raw/discovery.tsv`: rows=23084
- `p-table-call-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-table-call-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-table-call-20261002.tar.gz:artifact-counts`: regular_files=946
- `p-table-call-20261002.tar.gz:artifact-counts`: member_bytes=14088257
- `p-table-call-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 23,045 observation/field/table rows from 33 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 946 regular files and read 940 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-table-call-20261002/raw/import-types/layouts/nested-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/nested-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/import-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/callback-target-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/nested-image-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/second-hop/missing-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/second-hop/second-hop-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/second-hop/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

25 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-table-call-20261002.tar.gz.001.csv](p-table-call-20261002.tar.gz.001.csv), [p-table-call-20261002.tar.gz.002.csv](p-table-call-20261002.tar.gz.002.csv), [p-table-call-20261002.tar.gz.003.csv](p-table-call-20261002.tar.gz.003.csv).
