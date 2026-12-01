# sc-wk-175901-call-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-wk-175901-call-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/PRIORITY.md](../../archive/experiments/sc-static-calls/PRIORITY.md):

> Call groups,
> writer groups,
> independent checks.
> Raw `results/sc-wk-175901-call-effects-20261011.tar.gz` retains the reporter,
> receipts, failed indentation/schema reads and successful corrections, checks
> and input hashes. Only saved WK/M2 reports were read; no compiler round,
> canonical asset copy or guest was launched. The prior trace-buffer check and
> ranking repair remain in `results/sc-call-priority-145603-20261011.tar.gz`,
> with their key data.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-wk-175901-call-effects-20261011/check-failed.log`: KeyError: 'compiled'
- `sc-wk-175901-call-effects-20261011/commands.json`: commands[0].failed_attempt_exit=1
- `sc-wk-175901-call-effects-20261011/check-failed.log`: assert all(s['incremental'][k]['lost']==0 for k in ('compiled','admitted','closure_complete'))
- `sc-wk-175901-call-effects-20261011/check.log`: "verdict": "pass"
- `sc-wk-175901-call-effects-20261011/summary.json`: top_unknown_writers[12].reason=opaque_call_memory_effect
- `sc-wk-175901-call-effects-20261011/summary.json`: top_unknown_writers[13].reason=unmapped_code_residence
- `sc-wk-175901-call-effects-20261011/summary.json`: top_unknown_writers[14].reason=memory_intrinsic

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-wk-175901-call-effects-20261011.tar.gz.001.csv](sc-wk-175901-call-effects-20261011.tar.gz.001.csv).
