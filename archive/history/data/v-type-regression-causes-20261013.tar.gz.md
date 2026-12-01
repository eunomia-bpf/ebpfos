# v-type-regression-causes-20261013.tar.gz

Recorded 2026-10-10 from `results/v-type-regression-causes-20261013.tar.gz`. Run date 2026-10-13 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/TYPE-REGRESSION-CAUSES-20261013.md](../../../experiments/v-verifier/TYPE-REGRESSION-CAUSES-20261013.md):

> Readback uses WK `20261012T212637Z`'s saved verdicts and nine saved compiler
> inputs; no original body was reloaded. Key data
> and compressed raw `results/v-type-regression-causes-20261013/` retain the evidence.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-type-regression-causes-20261013/copy_strings.codegen.log.gz`: error: kernel-src/fs/exec.c:317:6: in function copy_strings i32 (i32, ptr, ptr): only small returns supported
- `v-type-regression-causes-20261013/typed-bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-type-regression-causes-20261013/typed-native-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3771910 (timeout)
- `v-type-regression-causes-20261013/is_prefetch.codegen.log.gz`: error: kernel-src/arch/x86/mm/fault.c:154:8: in function is_prefetch i32 (ptr, i64): only small returns supported
- `v-type-regression-causes-20261013/vt_ioctl.codegen.log.gz`: error: kernel-src/drivers/tty/vt/vt_ioctl.c:901:7: in function vt_ioctl i32 (ptr, i32, i64): only small returns supported
- `v-type-regression-causes-20261013/vt_ioctl.codegen.log.gz`: error: kernel-src/drivers/tty/vt/vt_ioctl.c:902:7: in function vt_ioctl i32 (ptr, i32, i64): only small returns supported

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 78 regular files and read 43 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-type-regression-causes-20261013.tar.gz.001.csv](v-type-regression-causes-20261013.tar.gz.001.csv).
