# r-unified-direct-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-direct-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 61,440 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The host inspection in `results/r-unified-direct-20261005/summary.json`
> reports 1,013/1,031 entries ready and 18 `native_btf_function_count_0`
> failures. Built, accepted, loaded and running are explicitly null. This is
> not a completed end-to-end measurement.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `r-unified-direct-20261005/entry-failures.tsv`: counts.first_failure.native_btf_function_count_0=18
- `r-unified-direct-20261005/entry-failures.tsv`: outcomes[0].first_failure=native_btf_function_count_0
- `r-unified-direct-20261005/entries.json`: __free_slab.error=native_btf_function_count_0
- `r-unified-direct-20261005/entries.json`: __get_pfnblock_flags_mask.error=native_btf_function_count_0
- `r-unified-direct-20261005/entries.json`: __sched_fork.error=native_btf_function_count_0
- `r-unified-direct-20261005/entry-failures.tsv`: outcomes[17].first_failure=native_btf_function_count_0
- `r-unified-direct-20261005/orchestration-tests.log`: .{"cohort": 2, "entry_ready": 1, "entry_failures": {"source_definition_missing": 1}, "built": null, "accepted": null, "loaded": null, "running": null, "compiled_calls": null, "fallbacks": null, "note": "Host LLVM entry diagnostic only; no BPF codegen or guest run."}
- `r-unified-direct-20261005/summary.json`: entry_failures.native_btf_function_count_0=18

The extract contains 9,329 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-direct-20261005.tar.gz.001.csv](r-unified-direct-20261005.tar.gz.001.csv).
