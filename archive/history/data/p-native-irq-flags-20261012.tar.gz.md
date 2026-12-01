# p-native-irq-flags-20261012.tar.gz

Recorded 2026-10-10 from `results/p-native-irq-flags-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-irq-flags-20261012.md](../../../experiments/p-asm-files/native-irq-flags-20261012.md):

> # Original IRQ flags boundary
>
> Raw: `results/p-native-irq-flags-20261012/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---:|---|
> | Register existing `native_save_fl` through the shared native list | 0; WK pending | Original ELF/BTF, registration compilation and original-header import/BPF relocation pass; registered-image KVM differential pending |

Recorded command/input/tool observations:

- `p-native-irq-flags-20261012/caller-import.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/native-set-compiler/btf-types.so -passes=ebpfos-native-set,verify /tmp/p-native-irq-flags-20261012/scope.bc -o /tmp/p-native-irq-flags-20261012/import.bc
- `p-native-irq-flags-20261012/registration-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !900, globals: !901, splitDebugInlining: false, nameTableKind: None)
- `p-native-irq-flags-20261012/registration-readback.log.gz`: !6536 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `p-native-irq-flags-20261012/frozen-plugin-shared-build.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `p-native-irq-flags-20261012/caller-import.log.gz`: LLVM ERROR: invalid native set at byte 2328 in /tmp/p-native-irq-flags-20261012/include/linux/ebpfos_native_set.def
- `p-native-irq-flags-20261012/caller-import.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/native-set-compiler/btf-types.so -passes=ebpfos-native-set,verify /tmp/p-native-irq-flags-20261012/scope.bc -o /tmp/p-native-irq-flags-20261012/import.bc
- `p-native-irq-flags-20261012/registration-readback.log.gz`: !6416 = !DIDerivedType(tag: DW_TAG_member, name: "verified", scope: !6411, file: !502, line: 1803, baseType: !1271, size: 1, offset: 25, flags: DIFlagBitField, extraData: i64 24)
- `p-native-irq-flags-20261012/frozen-plugin-build.log.gz`: /usr/bin/ld: failed to set dynamic section sizes: bad value
- `p-native-irq-flags-20261012/frozen-plugin-build.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 27 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-irq-flags-20261012.tar.gz.001.csv](p-native-irq-flags-20261012.tar.gz.001.csv).
