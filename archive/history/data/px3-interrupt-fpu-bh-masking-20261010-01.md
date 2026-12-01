# px3-interrupt-fpu-bh-masking-20261010-01

Recorded 2026-10-10 from `results/px3-interrupt-fpu-bh-masking-20261010-01`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 interrupt fpu bh masking 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-interrupt-fpu-bh-masking-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-interrupt-fpu-bh-masking-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-interrupt-fpu-bh-masking-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-interrupt-fpu-bh-masking-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.495446] PX3_BHFPU_CASE mode=2 trial=63 phase=1 depth=1 task_cpu=1 task_pc=513 task_irq=0 task_usable=1 task_soft=512 irq_cpu=1 irq_pc=66049 irq_soft=512 irq_hard=65536 irq_disabled=1 irq_usable=0 action=2 inside_fpu_usable=0 callback_words=0 irq_context_errors=0 scope_context_errors=0 ambient_context_errors=0 timeout=0 wait_ns=524660
- `px3-interrupt-fpu-bh-masking-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.495449] PX3_BHFPU_CASE mode=2 trial=63 phase=2 depth=0 task_cpu=1 task_pc=1 task_irq=0 task_usable=1 task_soft=0 irq_cpu=1 irq_pc=65538 irq_soft=0 irq_hard=65536 irq_disabled=1 irq_usable=1 action=1 inside_fpu_usable=0 callback_words=2 irq_context_errors=0 scope_context_errors=0 ambient_context_errors=0 timeout=0 wait_ns=526620
- `px3-interrupt-fpu-bh-masking-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.495452] PX3_BHFPU_RESULT trials=192 stages=384 interrupts=384 allowed_calls=192 guarded_skips=192 failures=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

This native KVM control delivers hard timers before and after nested bottom-half masking scopes, without any task-owned kernel FPU scratch. The [CSV](px3-interrupt-fpu-bh-masking-20261010-01.001.csv) retains task/interrupt permission, nesting, handler actions and produced words. Hard-interrupt SIMD permission is denied while a masking scope remains, although task permission stays true; it returns after the outer scope ends. Permitted handlers use the guarded FPU scope and refused handlers leave output untouched. This isolates masking from the active FPU owner in the earlier control. These are non-RT native observations, without a BPF component or general interrupt protocol claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-interrupt-fpu-bh-masking-20261010-01.001.csv](px3-interrupt-fpu-bh-masking-20261010-01.001.csv), [px3-interrupt-fpu-bh-masking-20261010-01.002.csv](px3-interrupt-fpu-bh-masking-20261010-01.002.csv).
