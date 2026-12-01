# p-native-trap-20261013

Recorded 2026-10-10 from `results/p-native-trap-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-trap-boundaries-20261013.md](../../../experiments/p-asm-files/native-trap-boundaries-20261013.md):

> # Original TRAP boundaries
>
> Raw: `results/p-native-trap-20261013/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Capture original BUG/WARN declarations; distinguish code-address dependencies from calls | 0 claimed; scoped `BUG_func` import reports zero calls | Existing UD2 family: 16 pairs, eight actual #UD pairs; unchanged, not rerun |

Recorded command/input/tool observations:

- `p-native-trap-20261013/native-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `p-native-trap-20261013/native-readback.log.gz`: !38 = distinct !DICompileUnit(language: DW_LANG_C11, file: !39, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `p-native-trap-20261013/native-readback.log.gz`: !41 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `p-native-trap-20261013/native-readback.log.gz`: !424 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !425}
- `p-native-trap-20261013/native-readback.log.gz`: !1219 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1220}
- `p-native-trap-20261013/summary.json.gz`: capture[0].elf_symbol_read_errors=0
- `p-native-trap-20261013/summary.json.gz`: capture[1].elf_symbol_read_errors=0
- `p-native-trap-20261013/summary.json.gz`: image[0].elf_symbol_read_errors=0
- `p-native-trap-20261013/native-readback.log.gz`: !1744 = !{!"__SCT__tp_func_mm_vmscan_kswapd_reclaim_fail"}
- `p-native-trap-20261013/native-readback.log.gz`: !1750 = !{!"__SCT__tp_func_percpu_alloc_percpu_fail"}
- `p-native-trap-20261013/native-readback.log.gz`: !5644 = !{i32 0, i32 4133, !"struct rc.error", !1775}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 32 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-trap-20261013.001.csv](p-native-trap-20261013.001.csv).
