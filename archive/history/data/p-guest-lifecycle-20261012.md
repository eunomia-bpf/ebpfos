# p-guest-lifecycle-20261012

Recorded 2026-10-10 from `results/p-guest-lifecycle-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p guest lifecycle 20261012. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-guest-lifecycle-20261012/kvm-controls-initial.log`: RuntimeError: controller-death: exit -9, expected (137,)
- `p-guest-lifecycle-20261012/poweroff-initial.serial.log`: qemu-system-x86_64: terminating on signal 15 from pid 2019726 (timeout)
- `p-guest-lifecycle-20261012/timeout.serial.log`: qemu-system-x86_64: terminating on signal 15 from pid 2020799 (timeout)
- `p-guest-lifecycle-20261012/kvm-controls.log`: {"mode": "controller-death", "rc": -9, "seconds": 1.182, "argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "512", "-smp", "1", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/.build/p-guest-lifecycle-20261012/controller-death.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "ready": true, "guest_memory_mb": 512, "guest_pid": 2021541, "timeout_pid": 2021540, "controller_pid": 2021539, "survivors": 0}
- `p-guest-lifecycle-20261012/kvm-controls-initial.log`: {"mode": "poweroff", "rc": 0, "seconds": 6.728, "argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "512", "-smp", "1", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/.build/p-guest-lifecycle-20261012/poweroff.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "ready": true, "guest_memory_mb": 512}
- `p-guest-lifecycle-20261012/kvm-controls-initial.log`: {"mode": "timeout", "rc": 124, "seconds": 20.096, "argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "512", "-smp", "1", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/.build/p-guest-lifecycle-20261012/timeout.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "ready": true, "guest_memory_mb": 512}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-guest-lifecycle-20261012.001.csv](p-guest-lifecycle-20261012.001.csv).
