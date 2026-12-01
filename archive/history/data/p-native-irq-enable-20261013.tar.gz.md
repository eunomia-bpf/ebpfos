# p-native-irq-enable-20261013.tar.gz

Recorded 2026-10-10 from `results/p-native-irq-enable-20261013.tar.gz`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-irq-enable-20261013.md](../../../experiments/p-asm-files/native-irq-enable-20261013.md):

> # Original IRQ-enable boundary
>
> Raw: `results/p-native-irq-enable-20261013/` (compressed, retained).
> Pairs CSV,
> summary CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Register original `native_irq_enable`; retain existing source-frame restoration | WK pending; three originals now compile | One balanced IRQ family: 4,096 candidate cases match 1,024 native cases; IF/data differences 0 |

Recorded command/input/tool observations:

- `p-native-irq-enable-20261013/family-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `p-native-irq-enable-20261013/family-readback.log.gz`: !32 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-irq-enable-20261013/oracle/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Mon Oct 12 03:37:13 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-irq-enable-20261013/candidate/ordinary.log.gz`: libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES
- `p-native-irq-enable-20261013/candidate/ordinary.log.gz`: libbpf: prog 'write_closure_driver': failed to load: -EACCES
- `p-native-irq-enable-20261013/oracle-module.log.gz`: make[2]: *** [/var/tmp/sc-native-inline-cr4-20261012/source/Makefile:2060: __external_modules_error] Error 1
- `p-native-irq-enable-20261013/oracle-module.log.gz`: make[1]: *** [/var/tmp/sc-native-inline-cr4-20261012/source/Makefile:248: __sub-make] Error 2
- `p-native-irq-enable-20261013/oracle-module.log.gz`: make: *** [Makefile:248: __sub-make] Error 2
- `p-native-irq-enable-20261013/three-original-readback.log.gz`: !1723 = !{!"__SCT__tp_func_percpu_alloc_percpu_fail"}
- `p-native-irq-enable-20261013/three-original-readback.log.gz`: !5616 = !{i32 0, i32 4133, !"struct rc.error", !6}
- `p-native-irq-enable-20261013/three-original-readback.log.gz`: !8022 = !DIDerivedType(tag: DW_TAG_member, name: "fail", scope: !7956, file: !7952, line: 98, baseType: !7968, size: 64, offset: 640)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 142 regular files and read 69 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-irq-enable-20261013.tar.gz.001.csv](p-native-irq-enable-20261013.tar.gz.001.csv).
