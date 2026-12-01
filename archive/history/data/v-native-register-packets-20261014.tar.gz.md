# v-native-register-packets-20261014.tar.gz

Recorded 2026-10-10 from `results/v-native-register-packets-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-REGISTER-PACKETS-20261014.md](../../../experiments/v-verifier/NATIVE-REGISTER-PACKETS-20261014.md):

> CSV cites compressed
> `results/v-native-register-packets-20261014/`: twelve final KVM triplets,
> separate-native records, host controls and source/tool snapshots. Initial missing
> retained debug parameters produced zero-argument export prototypes; imports
> refused before execution. A failed test link exposed wchar-size mismatch, then
> a retired encoder; pinned upstream pahole1.31 was rebuilt. A context-permission
> rejection was corrected with private test storage; verifier semantics stay.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-native-register-packets-20261014/differential-image-final-build/objtool.log.gz`: vmlinux.o: warning: objtool: .eh_frame+0x1fc98: data relocation to !ENDBR: __do_trace_x86_fpu_xstate_check_failed+0x0
- `v-native-register-packets-20261014/differential-image-final-build/objtool.log.gz`: vmlinux.o: warning: objtool: .eh_frame+0x657b8: data relocation to !ENDBR: bpf_selem_unlink_nofail+0x0
- `v-native-register-packets-20261014/differential-image-final-build/objtool.log.gz`: vmlinux.o: warning: objtool: .eh_frame+0x7879c: data relocation to !ENDBR: __do_trace_mm_vmscan_kswapd_reclaim_fail+0x0
- `v-native-register-packets-20261014/image-fixed-build/linux-final-link.log.gz`: removed VAR 24546 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549528 size=8 source_size=8 matches=0
- `v-native-register-packets-20261014/image-fixed-build/linux-final-link.log.gz`: kept 60713 types; removed 583 invalid allocation descriptions
- `v-native-register-packets-20261014/image-fixed-build/linux-zoffset-symbols.log.gz`: 00000000002da190 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 178 regular files and read 149 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-register-packets-20261014.tar.gz.001.csv](v-native-register-packets-20261014.tar.gz.001.csv), [v-native-register-packets-20261014.tar.gz.002.csv](v-native-register-packets-20261014.tar.gz.002.csv), [v-native-register-packets-20261014.tar.gz.003.csv](v-native-register-packets-20261014.tar.gz.003.csv), [v-native-register-packets-20261014.tar.gz.004.csv](v-native-register-packets-20261014.tar.gz.004.csv), [v-native-register-packets-20261014.tar.gz.005.csv](v-native-register-packets-20261014.tar.gz.005.csv), [v-native-register-packets-20261014.tar.gz.006.csv](v-native-register-packets-20261014.tar.gz.006.csv), [v-native-register-packets-20261014.tar.gz.007.csv](v-native-register-packets-20261014.tar.gz.007.csv), [v-native-register-packets-20261014.tar.gz.008.csv](v-native-register-packets-20261014.tar.gz.008.csv), [v-native-register-packets-20261014.tar.gz.009.csv](v-native-register-packets-20261014.tar.gz.009.csv).
