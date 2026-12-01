# px3-cmpxchg16b-alignment-faults-20261010-01

Recorded 2026-10-10 from `results/px3-cmpxchg16b-alignment-faults-20261010-01`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

This native KVM control compares locked 16-byte exchanges in task and actual hard-timer contexts on live, writable aligned/misaligned buffers. Its printk buffer overwrote the setup and task-context aligned-match records before dmesg was saved; the remaining records support only their named cases, while the aggregate result reports completed work. Missing cases were not reconstructed. Aligned mismatches return old memory words; misaligned faults retain input expected-register words even on mismatches. Fault-path success is assigned by exception fixup, not observed architectural ZF. This supplies no BPF admission, concurrent atomicity or general exception proof.

Recorded command/input/tool observations:

- `px3-cmpxchg16b-alignment-faults-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-cmpxchg16b-alignment-faults-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.930630] PX3_CX16_RESULT cases=512 interrupts=256 faults=256 exchanges=128 mismatches=128 failures=0
- `px3-cmpxchg16b-alignment-faults-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-cmpxchg16b-alignment-faults-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.665369] PX3_CX16_CASE context=0 mode=1 trial=0 offset=16 alignment=0 task_cpu=1 task_pc=1 cpu=1 pc=1 hard=0 irq_disabled=0 pf_disabled=0 cpu_after=1 pc_after=1 hard_after=0 irq_after=0 pf_after=0 old_lo=7277816997830721536 old_hi=7349874591868649472 input_lo=7277816997830721537 input_hi=7349874591868649473 output_lo=7277816997830721536 output_hi=7349874591868649472 new_lo=8430738502437568512 new_hi=8502796096475496448 memory_lo=7277816997830721536 memory_hi=7349874591868649472 fault=0 success=0 guards=0 elapsed_ns=40 wait_ns=0 context_errors=0 timeout=0
- `px3-cmpxchg16b-alignment-faults-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.930626] PX3_CX16_CASE context=1 mode=3 trial=63 offset=24 alignment=8 task_cpu=1 task_pc=1 cpu=1 pc=65537 hard=65536 irq_disabled=1 pf_disabled=0 cpu_after=1 pc_after=65537 hard_after=65536 irq_after=1 pf_after=0 old_lo=7277816997830721599 old_hi=7349874591868649535 input_lo=7277816997830721598 input_hi=7349874591868649534 output_lo=7277816997830721598 output_hi=7349874591868649534 new_lo=8430738502437568575 new_hi=8502796096475496511 memory_lo=7277816997830721599 memory_hi=7349874591868649535 fault=1 success=0 guards=0 elapsed_ns=4270 wait_ns=531540 context_errors=0 timeout=0
- `px3-cmpxchg16b-alignment-faults-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.947513] busybox (75) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-cmpxchg16b-alignment-faults-20261010-01.001.csv](px3-cmpxchg16b-alignment-faults-20261010-01.001.csv), [px3-cmpxchg16b-alignment-faults-20261010-01.002.csv](px3-cmpxchg16b-alignment-faults-20261010-01.002.csv).

Published [experiment analysis](../../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/README.md) and [experiment CSV](../../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/measurements.csv) retain the measured scope and earlier failures.
