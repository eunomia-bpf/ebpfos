# px3-sti-interrupt-delay-20261010-02

Recorded 2026-10-10 from `results/px3-sti-interrupt-delay-20261010-02`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

This second native KVM pending-timer control uses kthread_bind before the worker first wakes and checks CPU 1 in each trial, fixing the first run's affinity setup. It repeats STI/CLI, STI/store/CLI, POPF/store/CLI and repeated-STI windows. The captured rows stay on CPU 1 and retain the earlier marker/delivery outcomes: STI/CLI defers to the labelled join window, STI/store delivers after the store, and POPF/repeated-STI deliver before it. Recorded context checks pass and the guest exits zero. Timings include timer preparation and scheduling. This is native instruction-order evidence, with no compiler lowering, BPF admission or general interrupt-order proof.

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/proto/archive/native-abi/sti-interrupt-delay/README.md](../../../experiments/proto/archive/native-abi/sti-interrupt-delay/README.md).

Recorded command/input/tool observations:

- `px3-sti-interrupt-delay-20261010-02/linux-console.log.gz`: Booting from ROM...
[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-sti-interrupt-delay-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-sti-interrupt-delay-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.791372] PX3_STI_RESULT cases=256 interrupts=256 first_entries=192 fallback_entries=64 before_store=128 after_store=64 failures=0
- `px3-sti-interrupt-delay-20261010-02/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-sti-interrupt-delay-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.501176] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px3-sti-interrupt-delay-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.791368] PX3_STI_CASE mode=3 trial=63 task_cpu=1 task_pc=1 original_irq=1 pending_before=1 prepare_timeout=0 prepare_ns=1009440 first_delivered=1 first_marker=1 pending_after=0 pulse_irq=0 callback_phase=1 callback_marker=0 callback_cpu=1 callback_pc=65537 callback_hard=65536 callback_irq=0 saved_regs=1 saved_irq=1 final_irq=0 ambient_irq=1 context_errors=0 timeout=0 wait_ns=1043010
- `px3-sti-interrupt-delay-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.792147] busybox (76) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-sti-interrupt-delay-20261010-02.001.csv](px3-sti-interrupt-delay-20261010-02.001.csv).

The published [experiment analysis](../../../experiments/proto/archive/native-abi/sti-interrupt-delay/README.md) and [experiment CSV](../../../experiments/proto/archive/native-abi/sti-interrupt-delay/measurements.csv) preserve the measured scope and earlier failures.
