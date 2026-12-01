# v-allocation-abi-20261010.tar.gz

Recorded 2026-10-10 from `results/v-allocation-abi-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 7,020,544 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/ALLOCATION-ABI-20261010.md](../../../experiments/v-verifier/ALLOCATION-ABI-20261010.md):

> CSV extract. Raw:
> `results/v-allocation-abi-20261010/`, compressed to
> `results/v-allocation-abi-20261010.tar.gz`. `linux-commands.json` records only
> `__vmalloc_node_noprof` and `vmalloc_user_noprof`, extracted from WK's prepared
> IR in place. Whole-image verification remains exclusively WK's batch.

Recorded command/input/tool observations:

- `v-allocation-abi-20261010/host-address/returned-caller-first-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-allocation-abi-20261010/host-address/returned-caller-first-ir.log`: !30 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-allocation-abi-20261010/host-address/returned-changed-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-allocation-abi-20261010/__vmalloc_node_noprof/baseline-object.log`: error: kernel-src/mm/vmalloc.c:4124:9: in function __vmalloc_node_noprof ptr (i64, i64, i32, i32, ptr): 0x60e93adb1440: i64 = GlobalAddress<ptr @__vmalloc_node_range_noprof> 0, kernel-src/mm/vmalloc.c:4124:9 too many arguments
- `v-allocation-abi-20261010/__vmalloc_node_noprof/baseline-object.log`: <inline asm>:5:2: error: invalid register/token name
- `v-allocation-abi-20261010/__vmalloc_node_noprof/baseline-object.log`: <inline asm>:20:2: error: invalid register/token name
- `v-allocation-abi-20261010.tar.gz:artifact-counts`: member_bytes=21080386
- `v-allocation-abi-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=29
- `v-allocation-abi-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=12

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 953 regular files and read 486 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-allocation-abi-20261010.tar.gz.001.csv](v-allocation-abi-20261010.tar.gz.001.csv).
