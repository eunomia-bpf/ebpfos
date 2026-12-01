# p-native-binding-bulk-20261013

Recorded 2026-10-10 from `results/p-native-binding-bulk-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native binding bulk 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-binding-bulk-20261013/after-24-dis.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `p-native-binding-bulk-20261013/after-24-dis.log.gz`: !67 = distinct !DICompileUnit(language: DW_LANG_C11, file: !68, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `p-native-binding-bulk-20261013/after-24-dis.log.gz`: !7811 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7812, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-binding-bulk-20261013/after-24-dis.log.gz`: !2887 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !730, file: !656, line: 100, baseType: !2888, size: 64, offset: 128)
- `p-native-binding-bulk-20261013/after-24-dis.log.gz`: !7270 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !7257, file: !2202, line: 1318, baseType: !625, size: 8, offset: 392)
- `p-native-binding-bulk-20261013/after-24-dis.log.gz`: !922 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !919, file: !830, line: 625, baseType: !9, size: 64, offset: 128)
- `p-native-binding-bulk-20261013/after-24-dis.log.gz`: !5849 = !DIDerivedType(tag: DW_TAG_member, name: "tailcall_bypass", scope: !5846, file: !2202, line: 1797, baseType: !370, size: 64, offset: 64)
- `p-native-binding-bulk-20261013/setup-first/before-12-native-declarations.log.gz`: #9 0x000076f388a88bbf (anonymous namespace)::restoreNativeInlineFrames(llvm::Module&, ebpfos::ImageTypes&, ebpfos::native_set::List const&, unsigned int&) btf_type_pass.cpp:0:0
- `p-native-binding-bulk-20261013/setup-first/before-12-native-declarations.log.gz`: #10 0x000076f388a7d344 (anonymous namespace)::NativeSet::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) btf_type_pass.cpp:0:0
- `p-native-binding-bulk-20261013/setup-first/before-12-native-declarations.log.gz`: #11 0x000076f388a7cf2c llvm::detail::PassModel<llvm::Module, (anonymous namespace)::NativeSet, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) btf_type_pass.cpp:0:0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 669 regular files and read 618 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-binding-bulk-20261013.001.csv](p-native-binding-bulk-20261013.001.csv).
