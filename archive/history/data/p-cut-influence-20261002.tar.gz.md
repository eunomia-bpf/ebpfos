# p-cut-influence-20261002.tar.gz

Recorded 2026-10-10 from `results/p-cut-influence-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/cut-sensitivity/site-influence.md](../../../docs/history/retired-archive/experiments/p-planner/cut-sensitivity/site-influence.md):

> Raw per-key cases are in `results/p-cut-influence-20261002/pipe.tsv`.
> The script checks the 1× baseline against the committed `contract.yaml` and
> does not change it. No new guest was run; E2's original dynamic count came
> from a real KVM trace. No component was admitted or executed in this step.
> Arena compat isolation is not verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-cut-influence-20261002/pipe.tsv`: rows=64
- `p-cut-influence-20261002.tar.gz:artifact-counts`: regular_files=2
- `p-cut-influence-20261002.tar.gz:artifact-counts`: member_bytes=4907

The extract contains 986 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-cut-influence-20261002.tar.gz.001.csv](p-cut-influence-20261002.tar.gz.001.csv).
