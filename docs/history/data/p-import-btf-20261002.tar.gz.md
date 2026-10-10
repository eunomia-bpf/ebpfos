# p-import-btf-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-import-btf-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 589,824 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/effect-classification/service-btf.md](../../../docs/history/retired-experiments/p-planner/effect-classification/service-btf.md):

> ```sh
> python3 tools/componentizer/plan/service_btf_compare.py \
>   --services results/p-service-dwarf-20261002/service-dwarf.tsv \
>   --image results/p-planner-20261001/build/vmlinux \
>   --probe results/p-import-btf-20261002/btf-function-probe \
>   --out results/p-service-btf-20261002/service-btf.tsv
> ```

From [docs/history/retired-experiments/p-planner/import-btf/summary.md](../../../docs/history/retired-experiments/p-planner/import-btf/summary.md):

> This check compares integer width, floating-point width and opaque pointer
> positions. It does not prove pointee compatibility, pointer provenance,
> ownership, lifetime, valid calling context or kfunc admission. The cut,
> crossing counts, coverage and external ops-slot BTF results are unchanged.
> Raw compiler/probe/planner output: `results/p-import-btf-20261002/`. The
> dynamic weights still come from E2's earlier KVM trace; this static audit did
> not run a new guest.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-import-btf-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-import-btf-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-import-btf-20261002/raw/discovery.tsv`: counts.kind.callback=266
- `p-import-btf-20261002/raw/discovery.tsv`: counts.kind.syscall_table=369
- `p-import-btf-20261002/raw/discovery.tsv`: counts.kind.exported_symbol=10278
- `p-import-btf-20261002/raw/discovery.tsv`: counts.kind.module_import=298
- `p-import-btf-20261002/probe.tsv`: small_rows[0].status=abi_shape
- `p-import-btf-20261002/probe.tsv`: small_rows[1].status=abi_shape
- `p-import-btf-20261002/probe.tsv`: small_rows[2].status=abi_shape
- `p-import-btf-20261002/probe.tsv`: small_rows[3].status=abi_shape
- `p-import-btf-20261002/probe.tsv`: small_rows[4].status=abi_shape
- `p-import-btf-20261002/probe.tsv`: small_rows[5].status=abi_shape

The extract contains 8,774 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-import-btf-20261002.tar.gz.key-001.csv](p-import-btf-20261002.tar.gz.key-001.csv).
