# proto-native-sibling-calls-20261010

Recorded 2026-10-10 from `results/proto-native-sibling-calls-20261010`. Run date 2026-10-10 (name); lane PROTO; stored allocation 1,855,488 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/native-sibling-calls/README.md](../../../experiments/proto/native-sibling-calls/README.md):

> **Raw path.** `results/proto-native-sibling-calls-20261010/`: compressed guest
> serial, 404 sample pairs, result JSON, compiler commands, both native object
> sets and disassemblies, and the exact measured binary (about 1.7 MiB total).
> The canonical image is read in place; no canonical IR or BTF is used.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-native-sibling-calls-20261010/kvm-serial.txt.gz`: {"argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-smp", "1", "-m", "2048", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/results/proto-native-sibling-calls-20261010/work/initramfs.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "qemu_rc": 0}
- `proto-native-sibling-calls-20261010/kvm-serial.txt.gz`: bugs		: sysret_ss_attrs spectre_v1 spectre_v2 spec_store_bypass retbleed smt_rsb ibpb_no_ret spectre_v2_user
- `proto-native-sibling-calls-20261010/kvm-serial.txt.gz`: result name=direct native_tail_cycles=5.701660 native_call_cycles=8.704834 paired_extra_cycles=3.003418 paired_extra_ticks=2.003418 empty_cycles=15834 sum=522240 samples=101 iterations=4096
- `proto-native-sibling-calls-20261010/timing.txt.gz`: result name=indirect-2 native_tail_cycles=8.239258 native_call_cycles=10.247314 paired_extra_cycles=2.001465 paired_extra_ticks=1.332031 empty_cycles=15764 sum=524288 samples=101 iterations=4096
- `proto-native-sibling-calls-20261010/timing.txt.gz`: result name=indirect-8 native_tail_cycles=9.424805 native_call_cycles=11.397217 paired_extra_cycles=1.985107 paired_extra_ticks=1.321289 empty_cycles=15584 sum=520192 samples=101 iterations=4096
- `proto-native-sibling-calls-20261010/timing.txt.gz`: result name=indirect-64 native_tail_cycles=9.917725 native_call_cycles=11.973877 paired_extra_cycles=2.057617 paired_extra_ticks=1.375000 empty_cycles=15618 sum=417792 samples=101 iterations=4096

The extract contains 156 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 33 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [proto-native-sibling-calls-20261010.001.csv](proto-native-sibling-calls-20261010.001.csv).
