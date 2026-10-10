# px3-interrupt-smap-access-flag-20261010-01

Recorded 2026-10-10 from `results/px3-interrupt-smap-access-flag-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

This command-ordinal-width run was captured during fixture preparation. Its CSV preserves the available input/build observations; no completed guest result was captured. The growing raw remains held for review of subsequent verdicts and execution output before retirement.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 interrupt smap access flag 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-interrupt-smap-access-flag-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-interrupt-smap-access-flag-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-interrupt-smap-access-flag-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.973736] PX3_AC_RESULT cases=128 interrupts=128 body_matches=128 restored_set=64 failures=0
- `px3-interrupt-smap-access-flag-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-interrupt-smap-access-flag-20261010-01/guest-logs.tar.gz:cpu.log`: bugs		: sysret_ss_attrs spectre_v1 spectre_v2 spec_store_bypass retbleed smt_rsb ibpb_no_ret spectre_v2_user
- `px3-interrupt-smap-access-flag-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.430835] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px3-interrupt-smap-access-flag-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.973732] PX3_AC_CASE mode=1 trial=63 task_cpu=1 task_pc=1 original_ac=0 original_irq=1 armed_ac=1 armed_irq=1 saved_regs=1 saved_ac=1 saved_irq=1 callback_ac=0 callback_after_ac=0 callback_irq=0 callback_cpu=1 callback_pc=65537 callback_hard=65536 callback_smap=1 checksum=2580 expected_checksum=2580 returned_ac=1 returned_irq=1 cleared_ac=0 cleared_irq=0 ambient_ac=0 ambient_smap=1 context_errors=0 timeout=0 wait_ns=535920
- `px3-interrupt-smap-access-flag-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.979273] busybox (75) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-interrupt-smap-access-flag-20261010-01.001.csv](px3-interrupt-smap-access-flag-20261010-01.001.csv).
