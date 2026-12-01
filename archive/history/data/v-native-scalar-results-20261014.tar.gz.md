# v-native-scalar-results-20261014.tar.gz

Recorded 2026-10-10 from `results/v-native-scalar-results-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-SCALAR-RESULTS-20261014.md](../../../experiments/v-verifier/NATIVE-SCALAR-RESULTS-20261014.md):

> CSV cites `results/v-native-scalar-results-20261014/`: paired group receipts in `{baseline,candidate}/kvm/`, differential outputs/verifier logs in `differential/`, invalid receipts in `negative/kvm/`, and selected inputs/tools/commands in `checks.tar.gz`. Native source bodies and 1,570 preceding prototype graphs remain unchanged. Four recovered compiler losses: `create_pipe_files`, `shmem_get_inode`, `inode_update_time`, `proc_pid_make_inode`. No source mutator executes.

Recorded command/input/tool observations:

- `v-native-scalar-results-20261014/differential/first-import.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/v-native-scalar-results-20261014/types.so -passes=ebpfos-native-set,verify /workspaces/repository/.build/v-native-scalar-results-20261014/differential/source.bc -o /workspaces/repository/.build/v-native-scalar-results-20261014/differential/native.bc

Observed results (source statements, including failed attempts):

- `v-native-scalar-results-20261014/differential-image-build/objtool.log.gz`: vmlinux.o: warning: objtool: .eh_frame+0x221f4: data relocation to !ENDBR: __do_trace_x86_fpu_xstate_check_failed+0x0
- `v-native-scalar-results-20261014/differential-image-build/objtool.log.gz`: vmlinux.o: warning: objtool: .eh_frame+0x67d14: data relocation to !ENDBR: bpf_selem_unlink_nofail+0x0
- `v-native-scalar-results-20261014/differential-image-build/objtool.log.gz`: vmlinux.o: warning: objtool: .eh_frame+0x7acf8: data relocation to !ENDBR: __do_trace_mm_vmscan_kswapd_reclaim_fail+0x0
- `v-native-scalar-results-20261014/evidence.json.gz`: counts.candidate.not_compiled=60
- `v-native-scalar-results-20261014/evidence.json.gz`: counts.candidate.rejected=6
- `v-native-scalar-results-20261014/evidence.json.gz`: counts.candidate.not_checked=15

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 110 regular files and read 99 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-scalar-results-20261014.tar.gz.001.csv](v-native-scalar-results-20261014.tar.gz.001.csv), [v-native-scalar-results-20261014.tar.gz.002.csv](v-native-scalar-results-20261014.tar.gz.002.csv), [v-native-scalar-results-20261014.tar.gz.003.csv](v-native-scalar-results-20261014.tar.gz.003.csv), [v-native-scalar-results-20261014.tar.gz.004.csv](v-native-scalar-results-20261014.tar.gz.004.csv).
