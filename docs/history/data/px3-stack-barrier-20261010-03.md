# px3-stack-barrier-20261010-03

Recorded 2026-10-10 from `results/px3-stack-barrier-20261010-03`. Run date 2026-10-10 (name); lane PX3; stored allocation 290,816 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 stack barrier 20261010 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-stack-barrier-20261010-03/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `px3-stack-barrier-20261010-03/build.log.gz`: !15 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `px3-stack-barrier-20261010-03/build.log.gz`: !19 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `px3-stack-barrier-20261010-03/build.log.gz`: 000000000000006d:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-stack-barrier-20261010-03/build.log.gz`: 00000000000000d8:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-stack-barrier-20261010-03/build.log.gz`: 00000000000001d9:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-stack-barrier-20261010-03/native/jit2-disassembly.log.gz`: 33: 74 02                        	je	0x37 <_binary__workspaces_repository_results_px3_stack_barrier_20261010_03_build_3wx6timk_jit_bin_start+0x37>
- `px3-stack-barrier-20261010-03/native/jit2-disassembly.log.gz`: 35: eb f0                        	jmp	0x27 <_binary__workspaces_repository_results_px3_stack_barrier_20261010_03_build_3wx6timk_jit_bin_start+0x27>
- `px3-stack-barrier-20261010-03/native/jit2-disassembly.log.gz`: 3c: e9 17 b6 66 ce               	jmp	0xffffffffce66b658 <_binary__workspaces_repository_results_px3_stack_barrier_20261010_03_build_3wx6timk_jit_bin_end+0xffffffffce66b617>

The extract contains 1,085 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px3-stack-barrier-20261010-03.001.csv](px3-stack-barrier-20261010-03.001.csv).
