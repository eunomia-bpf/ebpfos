# p-nested-layout-20261002.tar.gz

Recorded 2026-10-10 from `results/p-nested-layout-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 708,608 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/import-layout/nested-summary.md](../../../docs/history/retired-experiments/p-planner/import-layout/nested-summary.md):

> From the same Kbuild object DWARF, the planner compared one hop of named
> `struct`/`union` pointer members in the five matching direct aggregate
> pointees (`bio`, `page`, and `net_device`). Across those five consumer/provider
> pairs, 93 target occurrences were found: 48 printed layouts match, 39 have
> no layout in either object, and 6 lack the consumer layout. There were no
> observed layout mismatches. Each import now carries these status counts in
> `contract.yaml`; the per-target results and `pahole` dumps are under
> `results/p-nested-layout-20261002/raw/import-types/layouts/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-nested-layout-20261002/raw/discovery.tsv`: rows=23084
- `p-nested-layout-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-nested-layout-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-nested-layout-20261002.tar.gz:artifact-counts`: regular_files=428
- `p-nested-layout-20261002.tar.gz:artifact-counts`: member_bytes=7405712
- `p-nested-layout-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The extract contains 13,270 observation/field/table rows from 24 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 428 regular files and read 424 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-nested-layout-20261002/raw/import-types/layouts/nested-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-layout-20261002/raw/import-types/layouts/import-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-layout-20261002/raw/import-types/layouts/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-layout-20261002/raw/import-types/import-dwarf-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-layout-20261002/raw/import-types/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-layout-20261002/raw/service-gap-objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-layout-20261002/raw/composition-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-layout-20261002/fixture/prototypes.tsv: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-nested-layout-20261002.tar.gz.001.csv](p-nested-layout-20261002.tar.gz.001.csv), [p-nested-layout-20261002.tar.gz.002.csv](p-nested-layout-20261002.tar.gz.002.csv), [p-nested-layout-20261002.tar.gz.header-audit.csv](p-nested-layout-20261002.tar.gz.header-audit.csv).
