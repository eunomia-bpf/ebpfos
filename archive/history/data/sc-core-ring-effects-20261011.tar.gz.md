# sc-core-ring-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-ring-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CORE-RING-EFFECTS-20261011.md](../../archive/experiments/sc-static-calls/CORE-RING-EFFECTS-20261011.md):

> Key CSV. Raw
> `results/sc-core-ring-effects-20261011/`, compressed after publication to
> `results/sc-core-ring-effects-20261011.tar.gz`: paired frozen sources/query,
> withdrawn patch/plugin/control, saved WK writer rows, checks and logs. Paired
> compiler baseline `5d33eb703`, libbpf headers `3fde97bea`, LLVM/Clang 18.1.3;
> the initial four-body diagnostic reuses frozen `906fb58ef` query sources from
> `results/sc-core-field-effects-20261011.tar.gz`. Canonical IR/BTF are read in
> place. No source instructions, verifier limits or target sets change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-core-ring-effects-20261011/checks.json`: baseline_failed_control=leading native array lost parent/field/width distinction
- `sc-core-ring-effects-20261011/integrity.json`: baseline/source/kernel/tools/lib/perf/Documentation/examples/counting.c=9f92e47cbaf266bbbabb3360f2e339b24286b529265b2b4af0e58d8a1b813cc9
- `sc-core-ring-effects-20261011/integrity.json`: baseline/source/kernel/tools/lib/perf/Documentation/libperf-counting.txt=970d8bdfc3fb6fb18d3977b92ec9266e948e054fd1361fa4ae7e131af7e844fd
- `sc-core-ring-effects-20261011/integrity.json`: baseline/source/kernel/tools/lib/str_error_r.c=a307a7169d5d6e80c734f15ad6675cde1b1f9890bdf1370c952f60136489fb44
- `sc-core-ring-effects-20261011/saved-writers.json`: [51].reason=opaque_indirect_memory_effect
- `sc-core-ring-effects-20261011/saved-writers.json`: [52].reason=opaque_indirect_memory_effect
- `sc-core-ring-effects-20261011/paired-candidate.log`: decay_va_pool_node: LLVM verified; printed body unchanged

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,022 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-core-ring-effects-20261011.tar.gz.001.csv](sc-core-ring-effects-20261011.tar.gz.001.csv).
