# p-effect-wait-net-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-effect-wait-net-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 585,728 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/effect-classification/summary.md](../../../docs/history/retired-experiments/p-planner/effect-classification/summary.md):

> The planner rerun preserved all cut positions, before/after crossing counts,
> inlined-helper counts, unresolved imports, same-build BTF checks, and the
> 337-candidate coverage screen. Raw generated tables:
> `results/p-effect-wait-net-20261002/`. The new classifications are semantic
> proposals. In particular, a wait binding must preserve
> `do_wait_intr_irq`'s unlock, interruptible sleep, and relock behavior;
> classification alone does not provide that binding, verifier admission, or
> execution. No new guest run was made. Arena compat supplies isolation, not
> verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-effect-wait-net-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-effect-wait-net-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-effect-wait-net-20261002/raw/discovery.tsv`: counts.kind.callback=266
- `p-effect-wait-net-20261002/raw/discovery.tsv`: counts.kind.syscall_table=369
- `p-effect-wait-net-20261002/raw/discovery.tsv`: counts.kind.exported_symbol=10278
- `p-effect-wait-net-20261002/raw/discovery.tsv`: counts.kind.module_import=298
- `p-effect-wait-net-20261002/generated/discovery-summary.tsv`: counts.kind.exported_symbol=1
- `p-effect-wait-net-20261002/generated/discovery-summary.tsv`: counts.kind.ops_table=1
- `p-effect-wait-net-20261002/generated/discovery-summary.tsv`: counts.kind.callback_unresolved=1
- `p-effect-wait-net-20261002/generated/discovery-summary.tsv`: counts.kind.syscall_table=1
- `p-effect-wait-net-20261002/generated/discovery-summary.tsv`: counts.kind.module_import=1
- `p-effect-wait-net-20261002/generated/discovery-summary.tsv`: counts.kind.callback=1

The extract contains 8,354 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-effect-wait-net-20261002.tar.gz.key-001.csv](p-effect-wait-net-20261002.tar.gz.key-001.csv).
