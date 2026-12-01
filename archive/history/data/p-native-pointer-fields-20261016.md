# p-native-pointer-fields-20261016

Recorded 2026-10-10 from `results/p-native-pointer-fields-20261016`. Run date 2026-10-16 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native pointer fields 20261016. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-pointer-fields-20261016/sched-4184-after.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-pointer-fields-20261016/types.so -passes=ebpfos-native-reconcile,verify /tmp/p-native-pointer-fields-20261016/sched-units/4184.bc -o /tmp/p-native-pointer-fields-20261016/4184-after.bc
- `p-native-pointer-fields-20261016/sched-4184-before.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-pointer-fields-20261016/types.so -passes=ebpfos-native-reconcile,verify /tmp/p-native-pointer-fields-20261016/sched-units/4184.bc -o /tmp/p-native-pointer-fields-20261016/4184-before.bc

Observed results (source statements, including failed attempts):

- `p-native-pointer-fields-20261016/all-export-summary.log`: "perf_trace_bpf_xdp_link_attach_failed",
- `p-native-pointer-fields-20261016/all-export-summary.log`: "perf_trace_mm_vmscan_kswapd_reclaim_fail",
- `p-native-pointer-fields-20261016/all-export-summary.log`: 0 {
- `p-native-pointer-fields-20261016/all-export-summary.log`: "entries": [
- `p-native-pointer-fields-20261016/all-export-summary.log`: {
- `p-native-pointer-fields-20261016/image-summary.log`: /workspaces/repository/.build/p-native-binding-bulk-20261014/pointer-fields/vmlinux.o: warning: objtool: .eh_frame+0xe5064: data relocation to !ENDBR: find_next_ancestor+0x0
- `p-native-pointer-fields-20261016/image-summary.log`: /workspaces/repository/.build/p-native-binding-bulk-20261014/pointer-fields/vmlinux.o: warning: objtool: .eh_frame+0xe5b88: data relocation to !ENDBR: ebpfos_native_init+0x0
- `p-native-pointer-fields-20261016/image-summary.log`: /workspaces/repository/.build/p-native-binding-bulk-20261014/pointer-fields/vmlinux.o: warning: objtool: .eh_frame+0xe62f4: data relocation to !ENDBR: p_checked_guard_controls+0x0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 83 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-pointer-fields-20261016/failed-first-all-export.json.gz: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [p-native-pointer-fields-20261016.001.csv](p-native-pointer-fields-20261016.001.csv).
