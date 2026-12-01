# sc-callback-results-20261013

Recorded 2026-10-10 from `results/sc-callback-results-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc callback results 20261013. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-callback-results-20261013/after-controls-build.log.gz`: .build/sc-callback-results-20261013/after/tools/componentizer/static_calls/test_object_types.cpp:4464:5: error: 'auto' deduced as 'PointerType' in declaration of 'pointer' and deduced as 'IntegerType' in declaration of 'word'
- `sc-callback-results-20261013/after-controls-build.log.gz`: .build/sc-callback-results-20261013/after/tools/componentizer/static_calls/test_object_types.cpp:4470:67: error: type 'PointerType *' cannot be narrowed to 'bool' in initializer list [-Wc++11-narrowing]
- `sc-callback-results-20261013/before-verified-3932.json.gz`: scoped_unknown_writes[0].reason=opaque_call_memory_effect
- `sc-callback-results-20261013/before-verified-3932.json.gz`: scoped_unknown_writes[1].reason=opaque_call_memory_effect
- `sc-callback-results-20261013/before-verified-3932.json.gz`: unattributed_writes[0].reason=opaque_indirect_memory_effect
- `sc-callback-results-20261013/before-verified-3933.json.gz`: scoped_unknown_writes[1].reason=opaque_call_memory_effect
- `sc-callback-results-20261013/before-verified-3933.json.gz`: unattributed_writes[0].reason=opaque_indirect_memory_effect
- `sc-callback-results-20261013/before-13826.json.gz`: unattributed_writes[0].reason=unmapped_code_residence

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 64 regular files and read 47 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-callback-results-20261013.001.csv](sc-callback-results-20261013.001.csv).
