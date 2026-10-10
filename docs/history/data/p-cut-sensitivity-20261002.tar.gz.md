# p-cut-sensitivity-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-cut-sensitivity-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/cut-sensitivity/summary.md](../../../docs/history/retired-experiments/p-planner/cut-sensitivity/summary.md):

> Raw `sensitivity.tsv` and exact changed sites in `changes.tsv` are under
> `results/p-cut-sensitivity-20261002/`. This step did not boot a new
> guest, change `contract.yaml`, admit a component, or establish ownership,
> locking or pointer lifetime. The dynamic counts came from E2's earlier real
> KVM trace. Arena compat isolation is not verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-cut-sensitivity-20261002/changes.tsv`: counts.kind.inside_function=20
- `p-cut-sensitivity-20261002/changes.tsv`: counts.kind.field_crossing=18
- `p-cut-sensitivity-20261002/changes.tsv`: counts.kind.import=18

The extract contains 559 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-cut-sensitivity-20261002.tar.gz.key-001.csv](p-cut-sensitivity-20261002.tar.gz.key-001.csv).
