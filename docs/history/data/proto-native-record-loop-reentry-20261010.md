# proto-native-record-loop-reentry-20261010

Recorded 2026-10-10 from `results/proto-native-record-loop-reentry-20261010`. Run date 2026-10-10 (name); lane PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto native record loop reentry 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-native-record-loop-reentry-20261010/first-kvm-serial.txt.gz`: Kernel panic - not syncing: Requested init /init failed (error -13).
- `proto-native-record-loop-reentry-20261010/results.json.gz`: attempts[0].initialization_error=Requested init /init failed (error -13)
- `proto-native-record-loop-reentry-20261010/first-kvm-serial.txt.gz`: {"argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-smp", "1", "-m", "2048", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/results/proto-native-record-loop-reentry-20261010/work/initramfs.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "qemu_rc": 0}
- `proto-native-record-loop-reentry-20261010/kvm-serial.txt.gz`: {"argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-smp", "1", "-m", "2048", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/results/proto-native-record-loop-reentry-20261010/work/initramfs.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "qemu_rc": 0}
- `proto-native-record-loop-reentry-20261010/results.json.gz`: attempts[1].initialization_error=
- `proto-native-record-loop-reentry-20261010/work/serial.txt`: bugs		: sysret_ss_attrs spectre_v1 spectre_v2 spec_store_bypass retbleed smt_rsb ibpb_no_ret spectre_v2_user

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 48 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-native-record-loop-reentry-20261010.001.csv](proto-native-record-loop-reentry-20261010.001.csv).
