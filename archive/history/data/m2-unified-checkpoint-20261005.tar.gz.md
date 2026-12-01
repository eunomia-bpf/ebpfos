# m2-unified-checkpoint-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-checkpoint-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-unified-rounds.md](../../../docs/history/m2-busybox-unified-rounds.md):

> Compiler checkpoint `03e2677bdb19`; raw `results/m2-unified-checkpoint-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.
> Full classes and per-function outcomes: `results/m2-unified-checkpoint-20261005/report/summary.json`, `results/m2-unified-checkpoint-20261005/report/end-to-end.tsv`.
> Arena compat provides isolation, not verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-checkpoint-20261005/report/end-to-end.tsv`: counts.first_failure_stage.link=220
- `m2-unified-checkpoint-20261005/report/end-to-end.tsv`: counts.first_failure_stage.codegen=201
- `m2-unified-checkpoint-20261005/report/end-to-end.tsv`: rows=1031
- `m2-unified-checkpoint-20261005/build.tsv`: outcomes[440].reason=LLVM ERROR: indirect fault entry must return integer status
- `m2-unified-checkpoint-20261005/build.tsv`: outcomes[441].reason=LLVM ERROR: indirect fault entry must return integer status
- `m2-unified-checkpoint-20261005/build.tsv`: outcomes[442].reason=LLVM ERROR: indirect fault entry must return integer status

The extract contains 5,527 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-checkpoint-20261005.tar.gz.001.csv](m2-unified-checkpoint-20261005.tar.gz.001.csv).
