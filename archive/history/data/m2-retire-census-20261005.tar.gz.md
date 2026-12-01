# m2-retire-census-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-retire-census-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The obsolete `run-current.sh`, `load-frozen.py` and `run-committed-driver.py`
> are removed. The former census path imported the deleted Python ELF export
> normalizer and executed a historical Python driver. No removed generator was
> restored or called while retiring these adapters. Recorded census comparisons
> remain in history; they are not runnable substitutes for the unified pipeline.
> This deletion changes no object, admission or composed measurement:0/0/0.
> 54 unified-report tests and the remaining saved-frontier report test pass.
> Raw results/m2-retire-census-20261005.tar.gz records the dependency, snapshots
> and cited latest results; it contains no image or IR.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-retire-census-20261005/python/python/restored.tsv`: rows=0
- `m2-retire-census-20261005/result.json`: canonical.count=1062
- `m2-retire-census-20261005/result.json`: latest_completed.stock_admitted=18
- `m2-retire-census-20261005/result.json`: latest_same_object_canonical_load.stock_admitted=18
- `m2-retire-census-20261005/result.json`: movement.admitted=0

The extract contains 76 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-retire-census-20261005.tar.gz.001.csv](m2-retire-census-20261005.tar.gz.001.csv).
