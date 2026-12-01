# u-packet-lifetimes-20261010.tar.gz

Recorded 2026-10-10 from `results/u-packet-lifetimes-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 569,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/global-verification-attribution.md](../../../docs/lessons/global-verification-attribution.md):

> U's packet-lifetime control repeated this diagnostic mismatch: stock logs
> admitted `__wk_btf_7061636b65745f6e6573746564`, but the execution runner
> expected source name `packet_nested`. The first run executed zero BPF cases.
> Supplying the actual emitted BTF name completed 256 matching native/BPF cases;
> both attempts remain in `results/u-packet-lifetimes-20261010.tar.gz`.

Recorded command/input/tool observations:

- `u-packet-lifetimes-20261010/abi-regressions/ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !13, splitDebugInlining: false, nameTableKind: None)
- `u-packet-lifetimes-20261010/abi-regressions/ir.log`: !23 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `u-packet-lifetimes-20261010/abi-regressions/pointer-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !25, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `u-packet-lifetimes-20261010/abi-regressions/baseline.log`: error: <unknown>:0:0: in function seven i64 (i64, i32, i64, i32, i8, i16, i64): stack arguments are not supported
- `u-packet-lifetimes-20261010/abi-regressions/baseline.log`: error: <unknown>:0:0: in function seven_pointer_result ptr (i64, i32, i64, i32, i8, i16, i64): stack arguments are not supported
- `u-packet-lifetimes-20261010/abi-regressions/baseline.log`: error: tools/componentizer/idioms/fixtures/scalar_arg_packets.c:132:22: in function __v_scalar_driver i32 (ptr): 0x63973b307bd0: i64 = GlobalAddress<ptr @seven_pointer_result> 0, tools/componentizer/idioms/fixtures/scalar_arg_packets.c:132:22 too many arguments
- `u-packet-lifetimes-20261010.tar.gz:artifact-counts`: member_bytes=2291471
- `u-packet-lifetimes-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=7
- `u-packet-lifetimes-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 177 regular files and read 118 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-packet-lifetimes-20261010.tar.gz.001.csv](u-packet-lifetimes-20261010.tar.gz.001.csv).
