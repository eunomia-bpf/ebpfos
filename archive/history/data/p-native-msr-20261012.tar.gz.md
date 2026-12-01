# p-native-msr-20261012.tar.gz

Recorded 2026-10-10 from `results/p-native-msr-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-msr-20261012.md](../../../experiments/p-asm-files/native-msr-20261012.md):

> # Original safe MSR boundary
>
> Raw: `results/p-native-msr-20261012/` (compressed, retained).
> Pairs CSV, summary CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Preserve selected functions' original call ABI; register `native_read_msr_safe` | 0 original admissions claimed; WK pending | 4,096/4,096 read/status pairs match; NULL, four-byte and read-only outputs reject |

Recorded command/input/tool observations:

- `p-native-msr-20261012/candidate-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !19, splitDebugInlining: false, nameTableKind: None)
- `p-native-msr-20261012/candidate-readback.log.gz`: !42 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-msr-20261012/original-safe-smp-readback.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !9, globals: !53, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-msr-20261012/oracle-readback.log.gz`: !5200 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !5190, file: !380, line: 1334, baseType: !1298, size: 8, offset: 392)
- `p-native-msr-20261012/oracle-readback.log.gz`: !6068 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !2106, file: !56, line: 100, baseType: !6069, size: 64, offset: 128)
- `p-native-msr-20261012/candidate-readback.log.gz`: !29 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !27, file: !22, line: 27, baseType: !15, size: 32)
- `p-native-msr-20261012/new-contracts.json.gz`: [0].elf_symbol_read_errors=0
- `p-native-msr-20261012/new-contracts.json.gz`: [1].elf_symbol_read_errors=0
- `p-native-msr-20261012/unretained-null-import.log.gz`: #9 0x0000761a4aac9dac llvm::detail::PassModel<llvm::Module, (anonymous namespace)::NativeSet, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) btf_type_pass.cpp:0:0
- `p-native-msr-20261012/null-readback.log.gz`: !35 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !33, file: !28, line: 27, baseType: !21, size: 32)
- `p-native-msr-20261012/short-readback.log.gz`: !37 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !35, file: !28, line: 27, baseType: !21, size: 32)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 145 regular files and read 100 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-msr-20261012.tar.gz.001.csv](p-native-msr-20261012.tar.gz.001.csv).
