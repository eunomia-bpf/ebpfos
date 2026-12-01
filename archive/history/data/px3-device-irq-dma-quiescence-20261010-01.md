# px3-device-irq-dma-quiescence-20261010-01

Recorded 2026-10-10 from `results/px3-device-irq-dma-quiescence-20261010-01`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 device irq dma quiescence 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-device-irq-dma-quiescence-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-device-irq-dma-quiescence-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-device-irq-dma-quiescence-20261010-01/probe-disassembly.log.gz`: c35: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-device-irq-dma-quiescence-20261010-01/build.log.gz`: c35: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-device-irq-dma-quiescence-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-device-irq-dma-quiescence-20261010-01/guest-logs.tar.gz:kernel.log`: [   11.364157] PX3_DMAQUIET_CASE mode=2 trial=15 generation=48 words=64 command_quiesced=6 status_quiesced=256 poison_quiesced=0 matches_quiesced=64 events_quiesced=0 scope_ns=106410 command_joined=6 status_joined=256 matches_joined=64 events_joined=0 events=1 timeout=0 unexpected=0 guards=0 command_final=6 final_status=0 slow_waits=0
- `px3-device-irq-dma-quiescence-20261010-01/guest-logs.tar.gz:kernel.log`: [   11.381562] PX3_DMAQUIET_RESULT trials=48 words=3072 joins=96 interrupts=48 failures=0 slow_waits=0 error=0
- `px3-device-irq-dma-quiescence-20261010-01/guest-logs.tar.gz:kernel.log`: [   11.383044] busybox (73) used greatest stack depth: 13216 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](px3-device-irq-dma-quiescence-20261010-01.001.csv) records a native KVM PCI driver control comparing interrupt masking and handler synchronization with explicitly joining an outstanding QEMU EDU DMA transfer. In the early-wait modes, IRQ calls return while DMA is still busy and its destination remains poisoned; the separate DMA join later produces completed data. Per-case and per-interrupt snapshots, context fields and timings are retained. Every submitted DMA is joined and the handler removed before freeing the buffer; no freed destination or cancellation is tested. The experiment establishes neither compiled eBPF behavior nor a generic hardware-stop or buffer-reclamation proof.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-device-irq-dma-quiescence-20261010-01.001.csv](px3-device-irq-dma-quiescence-20261010-01.001.csv).
