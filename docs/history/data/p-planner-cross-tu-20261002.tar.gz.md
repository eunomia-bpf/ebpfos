# p-planner-cross-tu-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 2 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-planner-cross-tu-20261002.tar.gz.header-audit.csv](p-planner-cross-tu-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/p-planner-cross-tu-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 1,753,088 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Raw planner output: `results/p-planner-cross-tu-20261002/combined-plan/` (untracked). The rerun reused the earlier in-Kbuild IR and inventory from `results/p-planner-20261001/`. Machine-readable counts are in `boundary-summary.tsv`; the full per-site proposal is in `contract.yaml` under `combined_cut`.

From [experiments/p-planner/boundary-summary.md](../../../experiments/p-planner/boundary-summary.md):

> Recorded raw evidence: `results/p-service-20261002/plan/`, `results/p-planner-cross-tu-20261002/combined-plan/`, `results/p-planner-20261001/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-planner-cross-tu-20261002/btf-generated/composition.tsv`: counts.type_status.LLVM_match_BTF_unchecked=953
- `p-planner-cross-tu-20261002/btf-generated/composition.tsv`: small_rows[0].type_status=LLVM_match_BTF_unchecked
- `p-planner-cross-tu-20261002/btf-generated/composition.tsv`: small_rows[1].type_status=LLVM_match_BTF_unchecked
- `p-planner-cross-tu-20261002/btf-generated/composition.tsv`: small_rows[2].type_status=LLVM_match_BTF_unchecked
- `p-planner-cross-tu-20261002/btf-generated/composition.tsv`: small_rows[3].type_status=LLVM_match_BTF_unchecked
- `p-planner-cross-tu-20261002/btf-generated/composition.tsv`: small_rows[4].type_status=LLVM_match_BTF_unchecked
- `p-planner-cross-tu-20261002/plan/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-planner-cross-tu-20261002/plan/discovery.tsv`: counts.kind.callback=266
- `p-planner-cross-tu-20261002/plan/discovery.tsv`: counts.kind.syscall_table=369
- `p-planner-cross-tu-20261002/plan/discovery.tsv`: counts.kind.exported_symbol=10278
- `p-planner-cross-tu-20261002/plan/discovery.tsv`: counts.kind.module_import=298
- `p-planner-cross-tu-20261002/plan/composition-edges.tsv`: counts.status.LLVM_type_match_BTF_unchecked=35346

The extract contains 24,978 observation/field/table rows from 30 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 45 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-planner-cross-tu-20261002.tar.gz.key-001.csv](p-planner-cross-tu-20261002.tar.gz.key-001.csv), [p-planner-cross-tu-20261002.tar.gz.key-002.csv](p-planner-cross-tu-20261002.tar.gz.key-002.csv), [p-planner-cross-tu-20261002.tar.gz.key-003.csv](p-planner-cross-tu-20261002.tar.gz.key-003.csv), [p-planner-cross-tu-20261002.tar.gz.key-004.csv](p-planner-cross-tu-20261002.tar.gz.key-004.csv).
