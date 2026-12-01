# m2-unified-followup-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-followup-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-unified-rounds.md](../../../docs/history/m2-busybox-unified-rounds.md):

> Compiler checkpoint `ce362c672ea3`; raw `results/m2-unified-followup-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.
> Full classes and per-function outcomes: `results/m2-unified-followup-20261005/report/summary.json`, `results/m2-unified-followup-20261005/report/end-to-end.tsv`.
> Arena compat provides isolation, not verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-followup-20261005/report/end-to-end.tsv`: counts.first_failure_stage.link=524
- `m2-unified-followup-20261005/report/end-to-end.tsv`: counts.first_failure_stage.codegen=464
- `m2-unified-followup-20261005/python/restored.tsv`: rows=0
- `m2-unified-followup-20261005/report/end-to-end.tsv`: rows=1031
- `m2-unified-followup-20261005/report/round.md`: | link | LLVM ERROR: indirect fault entry must return integer status (524) | 524 |
- `m2-unified-followup-20261005/report/round.md`: | codegen | LLVM ERROR: Not supported instr: <MCInst 26> (386); call_argument_limit (27); register_constraint_output:{cx} (13); … | 464 |
- `m2-unified-followup-20261005/report/round.md`: Full classes and per-function outcomes: `results/m2-unified-followup-20261005/report/summary.json`, `results/m2-unified-followup-20261005/report/end-to-end.tsv`.

The extract contains 160 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-followup-20261005.tar.gz.001.csv](m2-unified-followup-20261005.tar.gz.001.csv).
