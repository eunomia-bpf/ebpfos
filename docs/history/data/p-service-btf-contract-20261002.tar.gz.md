# p-service-btf-contract-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-service-btf-contract-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 667,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/effect-classification/service-btf-contract.md](../../../docs/history/retired-experiments/p-planner/effect-classification/service-btf-contract.md):

> The contract was regenerated from the saved in-Kbuild records, matching
> `vmlinux`, object DWARF, and service audit reports. Removing only the 114 new
> maps yields the previous parsed contract; all eight previously committed
> generated planner tables are byte identical. Raw comparison and generator
> output are under `results/p-service-btf-contract-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-service-btf-contract-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-service-btf-contract-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-service-btf-contract-20261002/raw/discovery.tsv`: counts.kind.callback=266
- `p-service-btf-contract-20261002/raw/discovery.tsv`: counts.kind.syscall_table=369
- `p-service-btf-contract-20261002/raw/discovery.tsv`: counts.kind.exported_symbol=10278
- `p-service-btf-contract-20261002/raw/discovery.tsv`: counts.kind.module_import=298
- `p-service-btf-contract-20261002/generated/btf-entry-checks.tsv`: counts.status.exact_type_ids=2
- `p-service-btf-contract-20261002/generated/btf-entry-checks.tsv`: counts.status.structural_match_type_ids_differ=2
- `p-service-btf-contract-20261002/generated/btf-entry-checks.tsv`: outcomes[0].status=exact_type_ids
- `p-service-btf-contract-20261002/generated/btf-entry-checks.tsv`: outcomes[1].status=exact_type_ids
- `p-service-btf-contract-20261002/generated/btf-entry-checks.tsv`: outcomes[2].status=structural_match_type_ids_differ
- `p-service-btf-contract-20261002/generated/btf-entry-checks.tsv`: outcomes[3].status=structural_match_type_ids_differ

The extract contains 13,707 observation/field/table rows from 23 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 242 regular files and read 241 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-service-btf-contract-20261002/raw/import-types/layouts/nested-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-service-btf-contract-20261002/raw/import-types/layouts/nested-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-service-btf-contract-20261002/raw/import-types/layouts/import-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-service-btf-contract-20261002/raw/import-types/layouts/nested-image-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-service-btf-contract-20261002/raw/import-types/layouts/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-service-btf-contract-20261002/raw/import-types/layouts/typedef-member-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-service-btf-contract-20261002/raw/import-types/import-dwarf-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-service-btf-contract-20261002/raw/import-types/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

19 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-service-btf-contract-20261002.tar.gz.key-001.csv](p-service-btf-contract-20261002.tar.gz.key-001.csv), [p-service-btf-contract-20261002.tar.gz.key-002.csv](p-service-btf-contract-20261002.tar.gz.key-002.csv).
