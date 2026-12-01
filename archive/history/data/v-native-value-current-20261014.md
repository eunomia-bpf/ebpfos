# v-native-value-current-20261014

Recorded 2026-10-10 from `results/v-native-value-current-20261014`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v native value current 20261014. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `v-native-value-current-20261014/controls/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `v-native-value-current-20261014/image-complete-build/linux-final-link.log.gz`: removed VAR 23837 __TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT .init.data offset=338552 size=24 source_size=24 matches=0
- `v-native-value-current-20261014/image-complete-build/linux-final-link.log.gz`: removed VAR 23839 __TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=338576 size=24 source_size=24 matches=0
- `v-native-value-current-20261014/image-complete-build/linux-final-link.log.gz`: removed VAR 24074 __TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT .init.data offset=339344 size=24 source_size=24 matches=0
- `v-native-value-current-20261014/image-build/linux-final-link.log.gz`: removed VAR 24504 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549528 size=8 source_size=8 matches=0
- `v-native-value-current-20261014/image-build/linux-final-link.log.gz`: kept 60678 types; removed 583 invalid allocation descriptions
- `v-native-value-current-20261014/image-build/linux-final-link.log.gz`: Failed to generate BTF for vmlinux

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 47 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-value-current-20261014.001.csv](v-native-value-current-20261014.001.csv).
