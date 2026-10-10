# p-table-call-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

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

- `p-table-call-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-table-call-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-table-call-20261002/raw/discovery.tsv`: counts.kind.callback=266
- `p-table-call-20261002/raw/discovery.tsv`: counts.kind.syscall_table=369
- `p-table-call-20261002/raw/discovery.tsv`: counts.kind.exported_symbol=10278
- `p-table-call-20261002/raw/discovery.tsv`: counts.kind.module_import=298
- `p-table-call-20261002/generated/btf-entry-checks.tsv`: counts.status.exact_type_ids=2
- `p-table-call-20261002/generated/btf-entry-checks.tsv`: counts.status.structural_match_type_ids_differ=2
- `p-table-call-20261002/generated/btf-entry-checks.tsv`: outcomes[0].status=exact_type_ids
- `p-table-call-20261002/generated/btf-entry-checks.tsv`: outcomes[1].status=exact_type_ids
- `p-table-call-20261002/generated/btf-entry-checks.tsv`: outcomes[2].status=structural_match_type_ids_differ
- `p-table-call-20261002/generated/btf-entry-checks.tsv`: outcomes[3].status=structural_match_type_ids_differ

The extract contains 22,957 observation/field/table rows from 32 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 946 regular files and read 939 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-table-call-20261002/raw/table-call-argument-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/nested-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/nested-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/import-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/nested-image-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/second-hop/missing-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/second-hop/second-hop-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-call-20261002/raw/import-types/layouts/second-hop/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

31 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-table-call-20261002.tar.gz.key-001.csv](p-table-call-20261002.tar.gz.key-001.csv), [p-table-call-20261002.tar.gz.key-002.csv](p-table-call-20261002.tar.gz.key-002.csv), [p-table-call-20261002.tar.gz.key-003.csv](p-table-call-20261002.tar.gz.key-003.csv).
