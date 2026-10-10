# proto-native-direct-history-20261010

Recorded 2026-10-10 from `results/proto-native-direct-history-20261010`. Run date 2026-10-10 (name); lane PROTO; stored allocation 1,835,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/native-direct-history/README.md](../../../experiments/proto/native-direct-history/README.md):

> Compressed raw (~1.7 MiB): frozen sources/builds, object/executable/disassembly, batch-byte comparison, addresses, KVM serial/identity, all samples/groups. Image read in place; no canonical copies/product changes/full batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-native-direct-history-20261010/kvm-serial.txt.gz`: {"argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-smp", "1", "-m", "2048", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/results/proto-native-direct-history-20261010/work/initramfs.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "qemu_rc": 0}
- `proto-native-direct-history-20261010/kvm-serial.txt.gz`: bugs		: sysret_ss_attrs spectre_v1 spectre_v2 spec_store_bypass retbleed smt_rsb ibpb_no_ret spectre_v2_user

The extract contains 1,576 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 21 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [proto-native-direct-history-20261010.001.csv](proto-native-direct-history-20261010.001.csv).
