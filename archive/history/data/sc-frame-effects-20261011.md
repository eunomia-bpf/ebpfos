# sc-frame-effects-20261011

Recorded 2026-10-10 from `results/sc-frame-effects-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc frame effects 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-frame-effects-20261011/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-frame-effects-20261011/saved-writers.json`: affected_functions.perf_trace_bpf_xdp_link_attach_failed=2
- `sc-frame-effects-20261011/saved-writers.json`: affected_functions.perf_trace_mm_vmscan_kswapd_reclaim_fail=2
- `sc-frame-effects-20261011/start-status.txt`: M tools/componentizer/btf_type_pass.cpp
- `sc-frame-effects-20261011/saved-writers.json`: groups[0].count=479
- `sc-frame-effects-20261011/saved-writers.json`: groups[1].count=225
- `sc-frame-effects-20261011/saved-writers.json`: selected_source_rows[13].reason=opaque_call_memory_effect
- `sc-frame-effects-20261011/saved-writers.json`: selected_source_rows[14].reason=opaque_call_memory_effect
- `sc-frame-effects-20261011/saved-writers.json`: selected_source_rows[15].reason=opaque_call_memory_effect

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 285 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-frame-effects-20261011.001.csv](sc-frame-effects-20261011.001.csv).
