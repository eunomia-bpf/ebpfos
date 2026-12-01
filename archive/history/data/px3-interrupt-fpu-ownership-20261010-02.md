# px3-interrupt-fpu-ownership-20261010-02

Recorded 2026-10-10 from `results/px3-interrupt-fpu-ownership-20261010-02`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/proto/archive/native-abi/interrupt-fpu-ownership/README.md](../../../experiments/proto/archive/native-abi/interrupt-fpu-ownership/README.md).

Recorded command/input/tool observations:

- `px3-interrupt-fpu-ownership-20261010-02/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-interrupt-fpu-ownership-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-interrupt-fpu-ownership-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.475921] PX3_FPU_RESULT trials=192 interrupts=192 allowed_calls=64 guarded_skips=64 deliberate_clobbers=64 failures=0
- `px3-interrupt-fpu-ownership-20261010-02/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-interrupt-fpu-ownership-20261010-02/guest-logs.tar.gz:cpu.log`: bugs		: sysret_ss_attrs spectre_v1 spectre_v2 spec_store_bypass retbleed smt_rsb ibpb_no_ret spectre_v2_user
- `px3-interrupt-fpu-ownership-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.241432] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px3-interrupt-fpu-ownership-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.475918] PX3_FPU_CASE mode=2 trial=63 task_cpu=1 task_pc=0 task_irq=0 task_usable=1 scope_pc=513 scope_soft=512 scope_usable=0 irq_cpu=1 irq_pc=66049 irq_soft=512 irq_hard=65536 irq_disabled=1 irq_usable=0 irq_action=3 irq_context_errors=0 callback_words=2 outer_old=0 outer_new=2 end_usable=1 context_errors=0 timeout=0 wait_ns=527980
- `px3-interrupt-fpu-ownership-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.476692] busybox (75) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

This is the later native KVM control of FPU ownership across hard timer entry. The [CSV](px3-interrupt-fpu-ownership-20261010-02.001.csv) preserves handler permission/action fields and original/replacement XMM words. Allowed handler use, guarded skips and deliberately unguarded clobbers retain separate expected outcomes. Bypassing the guard while a task owns kernel FPU state overwrites that task’s live words; the negative control does not establish safe use. The [experiment analysis](../../../experiments/proto/archive/native-abi/interrupt-fpu-ownership/README.md) supplies both runs’ scope. No BPF component or general FPU protocol was tested.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-interrupt-fpu-ownership-20261010-02.001.csv](px3-interrupt-fpu-ownership-20261010-02.001.csv).
