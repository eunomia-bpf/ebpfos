# v-overflow-results-20261010.tar.gz

Recorded 2026-10-10 from `results/v-overflow-results-20261010.tar.gz`. Run date 2026-10-10 (name); lane V; stored allocation 11,485,184 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Stock limits unchanged. **Open:** full-image gains, driver regressions,
> typed-memory result; switch-table reads through selected pointers still lose
> offset bounds (failed control retained). Overflow evidence:
> `results/v-overflow-results-20261010.tar.gz` (`summary.json`,
> `adjust-baseline-codegen.log`, `adjust.o`, `host/`, `differential-corner/`).
> Focused controls establish neither image admission nor boot. Read rules retain
> writer/escape/atomic/unknown-call/annotation exclusions; result inlining preserves effects.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-overflow-results-20261010/abi-regression.log`: RuntimeError: opt: unknown module pass 'ebpfos-pack-defined-return'
- `v-overflow-results-20261010/adjust-baseline-codegen.log`: error: kernel-src/kernel/bpf/verifier.c:14767:6: in function adjust_scalar_min_max_vals i32 (ptr, ptr, ptr, ptr): A call to built-in function '__multi3' is not supported.
- `v-overflow-results-20261010/abi-regression.log`: run("opt", "-load-pass-plugin=" + str(args.abi_plugin.resolve()),
- `v-overflow-results-20261010/abi-regression.log`: raise RuntimeError(result.stdout + result.stderr)
- `v-overflow-results-20261010/wk-regression-rows.json`: [8].subprogram_verdicts[0].subprogram=1
- `v-overflow-results-20261010/wk-regression-rows.json`: [8].subprogram_verdicts[0].verdict=rejected
- `v-overflow-results-20261010/wk-regression-rows.json`: [8].verdict_cache_key=c885d5de3f87698315d0f52a6a76533e645f6f6536c172ca70c1910f5dab0213

The extract contains 1,383 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 138 regular files and read 74 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-overflow-results-20261010.tar.gz.001.csv](v-overflow-results-20261010.tar.gz.001.csv).
