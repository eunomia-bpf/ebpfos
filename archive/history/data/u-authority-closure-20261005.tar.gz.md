# u-authority-closure-20261005.tar.gz

Recorded 2026-10-10 from `results/u-authority-closure-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 2,568,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The re-split now treats the report's `eligible` rows as the complete generated
> native set. A compiled-in callee can expose a deeper native call that was
> absent from the first split's binding table; that call must not be assumed
> registered. A regression fixture checks both an unlisted second-level callee
> and an explicitly eligible one. On the pinned image, root 1316 moved from
> 72 definitions and one native candidate to 73 definitions and zero native
> candidates: `_get_random_bytes` became a source fallback. The runner accepts
> `--native-authority-report` and includes its content hash in resume inputs.
> Raw split: `results/u-authority-closure-20261005/`. This is a host cut result;
> codegen, verifier admission and composed execution were not rerun. The latest
> exact-image cut remains 891 compiled / 224 admitted, with no measured change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-authority-closure-20261005/root-1316/functions.tsv`: rows=20895
- `u-authority-closure-20261005/root-1316/functions.tsv`: numeric.internal_calls.count=20895
- `u-authority-closure-20261005/root-1316/functions.tsv`: numeric.donor_calls.count=20895
- `u-authority-closure-20261005/root-1316/functions.tsv`: numeric.indirect_calls.count=20895
- `u-authority-closure-20261005/root-1316/bindings.tsv`: rows=26

The extract contains 176 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-authority-closure-20261005.tar.gz.001.csv](u-authority-closure-20261005.tar.gz.001.csv).
