# p-native-gsbase-20261013

Recorded 2026-10-10 from `results/p-native-gsbase-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-gsbase-20261013.md](../../../experiments/p-asm-files/native-gsbase-20261013.md):

> # Original GS register envelopes
>
> Raw: `results/p-native-gsbase-20261013/` (compressed, retained).
> Pairs CSV, summary CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Register original GS read/write and `current_save_fsgs` envelopes | WK pending; three native dependencies supplied | One GS family: 4,096 compiled observations match 1,024 native cases; zero GS/restore/IF guard differences |

Recorded command/input/tool observations:

- `p-native-gsbase-20261013/family-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `p-native-gsbase-20261013/family-readback.log.gz`: !29 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-gsbase-20261013/control4-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-gsbase-20261013/originals-readback.log.gz`: !5387 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !5374, file: !2089, line: 1318, baseType: !495, size: 8, offset: 392)
- `p-native-gsbase-20261013/originals-readback.log.gz`: !5874 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !600, file: !526, line: 100, baseType: !5875, size: 64, offset: 128)
- `p-native-gsbase-20261013/family-readback.log.gz`: !15 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !13, file: !7, line: 14, baseType: !16, size: 32)
- `p-native-gsbase-20261013/registration-pin.json.gz`: image_list_count=30
- `p-native-gsbase-20261013/registration-pin.json.gz`: kernel_pin_list_count=35
- `p-native-gsbase-20261013/candidate/save_no_boot.log.gz`: /control4.o PASS rc=-13 stage=load executed=false
- `p-native-gsbase-20261013/candidate/write_max.log.gz`: /control2.o PASS rc=0 stage=load executed=false
- `p-native-gsbase-20261013/candidate/save.log.gz`: /control4.o PASS rc=0 stage=load executed=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 133 regular files and read 90 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-gsbase-20261013.001.csv](p-native-gsbase-20261013.001.csv).
