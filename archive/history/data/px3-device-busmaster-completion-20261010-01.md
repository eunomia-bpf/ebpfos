# px3-device-busmaster-completion-20261010-01

Recorded 2026-10-10 from `results/px3-device-busmaster-completion-20261010-01`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/proto/archive/native-abi/device-busmaster-completion/README.md](../../../experiments/proto/archive/native-abi/device-busmaster-completion/README.md).

Recorded command/input/tool observations:

- `px3-device-busmaster-completion-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-device-busmaster-completion-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-device-busmaster-completion-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-device-busmaster-completion-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.518078] busybox (74) used greatest stack depth: 13808 bytes left
- `px3-device-busmaster-completion-20261010-01/guest-logs.tar.gz:kernel.log`: [   25.054355] PX3_DMABME_RESULT trials=80 words=5120 joins=240 failures=0 config_errors=0 slow_waits=0 error=0
- `px3-device-busmaster-completion-20261010-01/guest-logs.tar.gz:kernel.log`: [   25.054768] busybox (77) used greatest stack depth: 13216 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The native KVM control submits DMA commands to QEMU’s EDU PCI device while keeping bus mastering enabled, clearing it before or after submission, restoring it while active, or clearing it after completion. The [CSV](px3-device-busmaster-completion-20261010-01.001.csv) retains per-case command, permission, destination and timing observations. A command can clear RUN and raise its completion cause while the destination stays poisoned when permission remains clear. Restoring permission after completion does not write the destination; a fresh submission with permission enabled supplies the data control. All buffers remain allocated throughout. These device-specific observations still distinguish permission from command completion; they establish no cancellation or buffer-reclamation guarantee, and no compiled eBPF ran.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-device-busmaster-completion-20261010-01.001.csv](px3-device-busmaster-completion-20261010-01.001.csv).
