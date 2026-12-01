# px3-device-irq-completion-identity-20261010-01

Recorded 2026-10-10 from `results/px3-device-irq-completion-identity-20261010-01`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 device irq completion identity 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-device-irq-completion-identity-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-device-irq-completion-identity-20261010-01/guest-logs-recovered.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-device-irq-completion-identity-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-device-irq-completion-identity-20261010-01/guest-logs-recovered.tar.gz:kernel.log`: [   16.262265] PX3_DMAIRQ_RESULT trials=48 words=3072 joins=144 interrupts=64 failures=0 slow_waits=0 error=0
- `px3-device-irq-completion-identity-20261010-01/guest-logs-recovered.tar.gz:kernel.log`: [   16.262934] busybox (77) used greatest stack depth: 13288 bytes left
- `px3-device-irq-completion-identity-20261010-01/archive-recovery.json.gz`: original_error=Error:Invalid base64-encoded string: number of data characters (15829) cannot be 1 more than a multiple of 4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](px3-device-irq-completion-identity-20261010-01.001.csv) records a native PCI driver probe of QEMU EDU DMA completion interrupts in a KVM guest. It compares leaving a previous interrupt pending while starting a new transfer, acknowledging before submission, and enabling delivery only after joining the new transfer. A pending old interrupt can arrive while the new transfer is busy and its destination remains untouched; later completion is a separate observation. Per-interrupt register values, buffer contents, CPU context and elapsed times remain distinct from the final case checks. The final result reports no failures, while the original serial decoder error and separately recovered archive remain visible. The [device lesson](../../lessons/device-irq-status-versus-transfer-identity.md) records the limits of interpreting interrupt status as transfer identity. These native device-model observations establish no compiled eBPF behavior or result for other hardware.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-device-irq-completion-identity-20261010-01.001.csv](px3-device-irq-completion-identity-20261010-01.001.csv).
