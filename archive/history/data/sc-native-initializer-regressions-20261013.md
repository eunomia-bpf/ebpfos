# sc-native-initializer-regressions-20261013

Recorded 2026-10-10 from `results/sc-native-initializer-regressions-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc native initializer regressions 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-native-initializer-regressions-20261013/before-selected-import.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sc-native-initializer-regressions-20261013/before-types.so -passes=ebpfos-native-set,verify .build/sc-native-initializer-regressions-20261013/source-selected.bc -o .build/sc-native-initializer-regressions-20261013/before-selected.bc

Observed results (source statements, including failed attempts):

- `sc-native-initializer-regressions-20261013/select-build.log.gz`: .build/sc-native-initializer-regressions-20261013/select.cpp:12:14: error: use of undeclared identifier 'getLazyIRFileModule'; did you mean 'getLazyBitcodeModule'?
- `sc-native-initializer-regressions-20261013/select-build.log.gz`: .build/sc-native-initializer-regressions-20261013/select.cpp:12:34: error: no viable conversion from 'char *' to 'MemoryBufferRef'
- `sc-native-initializer-regressions-20261013/before-selected-import.log.gz`: LLVM ERROR: native inline frames require EBPFOS_NATIVE_INLINE_IR
- `sc-native-initializer-regressions-20261013/native-controls-initial.log.gz`: sentinel_refusal PASS
- `sc-native-initializer-regressions-20261013/native-controls-initial.log.gz`: missing_function_refusal PASS
- `sc-native-initializer-regressions-20261013/native-controls-initial.log.gz`: grammar_refusal PASS

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 110 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-initializer-regressions-20261013.001.csv](sc-native-initializer-regressions-20261013.001.csv).
