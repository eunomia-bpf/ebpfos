# m2-unified-console-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-console-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-unified-rounds.md](../../../docs/history/m2-busybox-unified-rounds.md):

> The retained four-vCPU log was reparsed directly with the report-only decoder.
> Two concatenated gzip frames with a missing separator were recovered by their
> separate payloads and CRCs; all 784 verdicts matched the previous report.
> Compiled 784 → 784, stock loads 6 → 6, running remains unmeasured.
> No new execution or compiler gain is claimed. 35 reporter tests pass.
> Raw `results/m2-unified-console-20261005/report/`; input
> `results/m2-unified-typed-load-20261005/guest-wire.log`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-console-20261005/report/end-to-end.tsv`: counts.first_failure_stage.resolve=711
- `m2-unified-console-20261005/report/end-to-end.tsv`: counts.first_failure_stage.codegen=205
- `m2-unified-console-20261005/report/end-to-end.tsv`: rows=1031
- `m2-unified-console-20261005/report/round.md`: Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-unified-console-20261005/report/import-hubs.tsv`.
- `m2-unified-console-20261005/report/round.md`: Full classes and per-function outcomes: `results/m2-unified-console-20261005/report/summary.json`, `results/m2-unified-console-20261005/report/end-to-end.tsv`.
- `m2-unified-console-20261005/python-start/restored.tsv`: rows=0

The extract contains 383 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-console-20261005.tar.gz.001.csv](m2-unified-console-20261005.tar.gz.001.csv).
