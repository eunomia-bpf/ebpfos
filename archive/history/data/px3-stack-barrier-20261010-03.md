# px3-stack-barrier-20261010-03

Recorded 2026-10-10 from `results/px3-stack-barrier-20261010-03`. Run date 2026-10-10 (name); workstream PX3; stored allocation 290,816 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 stack barrier 20261010 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-stack-barrier-20261010-03/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `px3-stack-barrier-20261010-03/build.log.gz`: !15 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `px3-stack-barrier-20261010-03/build.log.gz`: !19 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `px3-stack-barrier-20261010-03/build.log.gz`: 000000000000006d:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-stack-barrier-20261010-03/build.log.gz`: 00000000000000d8:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-stack-barrier-20261010-03/build.log.gz`: 00000000000001d9:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-stack-barrier-20261010-03/native/jit2-disassembly.log.gz`: 3c: e9 17 b6 66 ce               	jmp	0xffffffffce66b658 <_binary__workspaces_repository_results_px3_stack_barrier_20261010_03_build_3wx6timk_jit_bin_end+0xffffffffce66b617>
- `px3-stack-barrier-20261010-03:artifact-counts`: regular_files=36
- `px3-stack-barrier-20261010-03:artifact-counts`: member_bytes=167565

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-stack-barrier-20261010-03.001.csv](px3-stack-barrier-20261010-03.001.csv).
