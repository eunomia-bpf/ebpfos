# p-cut-sensitivity-20261002.tar.gz

Recorded 2026-10-10 from `results/p-cut-sensitivity-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/cut-sensitivity/summary.md](../../../docs/history/retired-archive/experiments/p-planner/cut-sensitivity/summary.md):

> Raw `sensitivity.tsv` and exact changed sites in `changes.tsv` are under
> `results/p-cut-sensitivity-20261002/`. This step did not boot a new
> guest, change `contract.yaml`, admit a component, or establish ownership,
> locking or pointer lifetime. The dynamic counts came from E2's earlier real
> KVM trace. Arena compat isolation is not verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-cut-sensitivity-20261002/sensitivity.tsv`: rows=16
- `p-cut-sensitivity-20261002/changes.tsv`: rows=56
- `p-cut-sensitivity-20261002/changes.tsv`: counts.kind.inside_function=20
- `p-cut-sensitivity-20261002/changes.tsv`: counts.kind.import=18
- `p-cut-sensitivity-20261002.tar.gz:artifact-counts`: regular_files=3
- `p-cut-sensitivity-20261002.tar.gz:artifact-counts`: member_bytes=5922

The extract contains 641 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-cut-sensitivity-20261002.tar.gz.001.csv](p-cut-sensitivity-20261002.tar.gz.001.csv).
