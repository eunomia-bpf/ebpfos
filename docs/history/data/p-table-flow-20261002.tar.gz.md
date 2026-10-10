# p-table-flow-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-table-flow-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 3,072,000 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/entry-table-flow.md](../../../experiments/p-planner/entry-table-flow.md):

> All stores are LLVM field index 2 in a 184-byte `struct file`. The same-image
> BTF names `f_op` as a `file_operations *` at byte 8 in all three size-matched
> variants. These are three uses but one provider store instruction. The saved
> Clang 18.1.3 Kbuild commands replayed `fs/anon_inodes.c` and `fs/file_table.c`;
> the root list, IR, trace TSV, replay log, and regenerated planner output are
> under `results/p-table-flow-20261002/`.

From [experiments/p-planner/entry-table-return.md](../../../experiments/p-planner/entry-table-return.md):

> The two pipe output stores are memory escapes; this analysis does not follow
> the later loads in `do_pipe_flags` or infer that either stored pointer reaches
> `fd_install`. The eventfd call is an observed direct SSA use, not a proof of
> successful registration, table lifetime, or safe update. The root list,
> result TSV and regenerated contract are under `results/p-table-flow-20261002/`;
> the saved Clang 18.1.3 consumer IR is under
> `results/p-table-field-20261002/ir/`. No new guest run or verifier admission
> is claimed. Only the three `caller_result_uses` fields change in the contract;
> the eight committed planner tables are byte identical.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-table-flow-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-table-flow-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-table-flow-20261002/raw/discovery.tsv`: counts.kind.callback=266
- `p-table-flow-20261002/raw/discovery.tsv`: counts.kind.syscall_table=369
- `p-table-flow-20261002/raw/discovery.tsv`: counts.kind.exported_symbol=10278
- `p-table-flow-20261002/raw/discovery.tsv`: counts.kind.module_import=298
- `p-table-flow-20261002/generated/btf-entry-checks.tsv`: counts.status.exact_type_ids=2
- `p-table-flow-20261002/generated/btf-entry-checks.tsv`: counts.status.structural_match_type_ids_differ=2
- `p-table-flow-20261002/generated/btf-entry-checks.tsv`: outcomes[0].status=exact_type_ids
- `p-table-flow-20261002/generated/btf-entry-checks.tsv`: outcomes[1].status=exact_type_ids
- `p-table-flow-20261002/generated/btf-entry-checks.tsv`: outcomes[2].status=structural_match_type_ids_differ
- `p-table-flow-20261002/generated/btf-entry-checks.tsv`: outcomes[3].status=structural_match_type_ids_differ

The extract contains 55,235 observation/field/table rows from 89 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,812 regular files and read 2,805 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-table-flow-20261002/return-roots.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-flow-20261002/raw/table-call-argument-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-flow-20261002/raw/import-types/layouts/nested-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-flow-20261002/raw/import-types/layouts/nested-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-flow-20261002/raw/import-types/layouts/import-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-flow-20261002/raw/import-types/layouts/nested-image-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-flow-20261002/raw/import-types/layouts/second-hop/missing-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-table-flow-20261002/raw/import-types/layouts/second-hop/second-hop-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review

77 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-table-flow-20261002.tar.gz.key-001.csv](p-table-flow-20261002.tar.gz.key-001.csv), [p-table-flow-20261002.tar.gz.key-002.csv](p-table-flow-20261002.tar.gz.key-002.csv), [p-table-flow-20261002.tar.gz.key-003.csv](p-table-flow-20261002.tar.gz.key-003.csv), [p-table-flow-20261002.tar.gz.key-004.csv](p-table-flow-20261002.tar.gz.key-004.csv), [p-table-flow-20261002.tar.gz.key-005.csv](p-table-flow-20261002.tar.gz.key-005.csv), [p-table-flow-20261002.tar.gz.key-006.csv](p-table-flow-20261002.tar.gz.key-006.csv), [p-table-flow-20261002.tar.gz.key-007.csv](p-table-flow-20261002.tar.gz.key-007.csv).
