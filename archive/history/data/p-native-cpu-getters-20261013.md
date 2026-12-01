# p-native-cpu-getters-20261013

Recorded 2026-10-10 from `results/p-native-cpu-getters-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native cpu getters 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-cpu-getters-20261013/pointer-old-rule.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-call-declarations-20261013/fixed-candidate-types.so -passes=ebpfos-native-set,verify /tmp/p-native-cpu-getters-20261013/frame-control/source.bc -o /tmp/p-native-cpu-getters-20261013/frame-control/before.bc
- `p-native-cpu-getters-20261013/pointer-after-dis.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `p-native-cpu-getters-20261013/pointer-after-dis.log.gz`: !9 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `p-native-cpu-getters-20261013/pointer-old-rule.log.gz`: LLVM ERROR: native inline native_pointer_frame: original body is not a single fixed-argument scalar or void boundary
- `p-native-cpu-getters-20261013/bulk-selection.log.gz`: "status": "failed"
- `p-native-cpu-getters-20261013/pointer-old-rule.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-call-declarations-20261013/fixed-candidate-types.so -passes=ebpfos-native-set,verify /tmp/p-native-cpu-getters-20261013/frame-control/source.bc -o /tmp/p-native-cpu-getters-20261013/frame-control/before.bc
- `p-native-cpu-getters-20261013/pointer-old-rule.log.gz`: #9 0x00007a84d94a73e6 (anonymous namespace)::restoreNativeInlineFrames(llvm::Module&, ebpfos::ImageTypes&, ebpfos::native_set::List const&, unsigned int&) btf_type_pass.cpp:0:0
- `p-native-cpu-getters-20261013/image/linux-final-link.log.gz`: removed VAR 27915 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549272 size=8 source_size=8 matches=0
- `p-native-cpu-getters-20261013/image/linux-final-link.log.gz`: kept 63056 types; removed 578 invalid allocation descriptions
- `p-native-cpu-getters-20261013/image/linux-zoffset-symbols.log.gz`: 00000000002d9e70 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 186 regular files and read 151 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-cpu-getters-20261013.001.csv](p-native-cpu-getters-20261013.001.csv).
