# p-native-io-delay-20261013

Recorded 2026-10-10 from `results/p-native-io-delay-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native io delay 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-io-delay-20261013/original-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `p-native-io-delay-20261013/original-readback.log.gz`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-io-delay-20261013/family-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-io-delay-20261013/original-readback.log.gz`: !413 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !414}
- `p-native-io-delay-20261013/original-readback.log.gz`: !1178 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1179}
- `p-native-io-delay-20261013/original-readback.log.gz`: !1274 = !{i32 0, i32 14529, !"__SCK__tp_func_mm_vmscan_kswapd_reclaim_fail", !1275}
- `p-native-io-delay-20261013/none-candidate/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-io-delay-20261013/none-candidate/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-io-delay-20261013/none-candidate/verifier.log.gz`: processed 91 insns (limit 1000000) max_states_per_insn 0 total_states 8 peak_states 8 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 433 regular files and read 117 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-io-delay-20261013.001.csv](p-native-io-delay-20261013.001.csv).
