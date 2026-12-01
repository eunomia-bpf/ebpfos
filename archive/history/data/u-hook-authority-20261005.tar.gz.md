# u-hook-authority-20261005.tar.gz

Recorded 2026-10-10 from `results/u-hook-authority-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The slot-form recipe now rejects `--program-type SYSCALL` when generating
> authority for a `RAW_TRACEPOINT` slot entry. Without this check the recipe
> overwrote the entry hook's program type and could select the syscall-only
> kfunc set for a raw tracepoint program. The mismatch failed before any build
> directory was created; raw diagnostic:
> `results/u-hook-authority-20261005/reject.log`. The latest full slot-form
> checkpoint remains **60/1,031 compiler candidates** with stock admission and
> composition unmeasured; this recipe correction has no measured count change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-hook-authority-20261005/reject.log`: ValueError: slot entry requires RAW_TRACEPOINT import authority

The extract contains 1 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-hook-authority-20261005.tar.gz.001.csv](u-hook-authority-20261005.tar.gz.001.csv).
