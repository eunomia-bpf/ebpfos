# p-native-idle-20261013.tar.gz

Recorded 2026-10-10 from `results/p-native-idle-20261013.tar.gz`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-idle-20261013.md](../../../experiments/p-asm-files/native-idle-20261013.md):

> # Original idle hardware boundary
>
> Raw: `results/p-native-idle-20261013/` (compressed, retained).
> Pairs CSV, summary CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Register original `default_idle` as a destructive native kfunc | WK pending; one native dependency supplied | Balanced idle/IRQ family: 4,096 compiled cases match 1,024 native cases; zero IF/data differences |

Recorded command/input/tool observations:

- `p-native-idle-20261013/original-readback.log.gz`: !6 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `p-native-idle-20261013/original-readback.log.gz`: !16 = distinct !DICompileUnit(language: DW_LANG_C11, file: !17, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `p-native-idle-20261013/original-readback.log.gz`: !33 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `p-native-idle-20261013/original-readback.log.gz`: !416 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !417}
- `p-native-idle-20261013/original-readback.log.gz`: !1211 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1212}
- `p-native-idle-20261013/original-readback.log.gz`: !1307 = !{i32 0, i32 14529, !"__SCK__tp_func_mm_vmscan_kswapd_reclaim_fail", !1308}
- `p-native-idle-20261013/candidate/no_boot.log.gz`: libbpf: failed to load object '/direct.o'
- `p-native-idle-20261013/candidate/no_boot.log.gz`: /direct.o PASS rc=-13 stage=load executed=false
- `p-native-idle-20261013/prior-irq-count-correction.json.gz`: count=26

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 92 regular files and read 63 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-idle-20261013.tar.gz.001.csv](p-native-idle-20261013.tar.gz.001.csv).
