# rt-wheel-layout-regression-20261013-01

Recorded 2026-10-10 from `results/rt-wheel-layout-regression-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/wheel-layout-analysis.md](../../archive/experiments/rt-component-runtime/wheel-layout-analysis.md):

> The first successful pair and regression pair remain in
> `results/rt-wheel-layout-20261013-02` and
> `results/rt-wheel-layout-regression-20261013-02`. Their native wrapper build
> warned about redefining the externally renamed owned symbol; a dedicated
> `RT_WHEEL_OWNED` macro removes that warning. One blank line's trailing spaces
> were also removed. Fresh final pairs retain unchanged complete histories and
> all five layout executables, while the preceding wheel's five executables and
> six complete histories still match its retained baseline. Final C/C++ snapshots
> match the committed source. Eight guests pass in total; no failed guest is
> omitted. Two initial host attempts (`rt-wheel-layout-20261013-01` and
> `rt-wheel-layout-regression-20261013-01`) reference a nonexistent
> `source-input.bc.gz` in the earlier failed wheel run and stop before any
> compilation or KVM; reruns use the retained successful selection. Their original
> failures and snapshots remain compressed. Attempts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-wheel-layout-regression-20261013-01/failure.log.gz`: FileNotFoundError: [Errno 2] No such file or directory: 'results/rt-wheel-component-20261013-02/source-input.bc.gz'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 37 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-wheel-layout-regression-20261013-01.001.csv](rt-wheel-layout-regression-20261013-01.001.csv).
