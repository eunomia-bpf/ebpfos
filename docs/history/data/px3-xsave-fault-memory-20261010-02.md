# px3-xsave-fault-memory-20261010-02

Recorded 2026-10-10 from `results/px3-xsave-fault-memory-20261010-02`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/proto/xsave-fault-memory/README.md](../../../experiments/proto/xsave-fault-memory/README.md).

Recorded command/input/tool observations:

- `px3-xsave-fault-memory-20261010-02/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-xsave-fault-memory-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-xsave-fault-memory-20261010-02/audit-summary.json.gz`: totals.failures=0
- `px3-xsave-fault-memory-20261010-02/probe-disassembly.log.gz`: df5: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-xsave-fault-memory-20261010-02/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-xsave-fault-memory-20261010-02/audit-summary.json.gz`: totals.cases=640
- `px3-xsave-fault-memory-20261010-02/audit-summary.json.gz`: totals.interrupts=320
- `px3-xsave-fault-memory-20261010-02/guest-logs.tar.gz:kernel.log`: [    2.628191] PX3_XSAVE_CHECK dirty=1 context=1 layout=3 slot=4 trial=6 xcr0_before=7 xcr0_after=7 cr4_before=3477232 cr4_after=3477232 armed=18 returned=18 value_errors=0 flag_errors=0 elapsed_ns=1900 wait_ns=568660 context_errors=0 timeout=0
- `px3-xsave-fault-memory-20261010-02/guest-logs.tar.gz:kernel.log`: [    2.628806] PX3_XSAVE_CHECK dirty=1 context=1 layout=3 slot=4 trial=7 xcr0_before=7 xcr0_after=7 cr4_before=3477232 cr4_after=3477232 armed=18 returned=18 value_errors=0 flag_errors=0 elapsed_ns=1600 wait_ns=577710 context_errors=0 timeout=0
- `px3-xsave-fault-memory-20261010-02/guest-logs.tar.gz:kernel.log`: [    2.628948] PX3_XSAVE_RESULT cases=640 interrupts=320 gp_cases=160 pf_cases=224 successes=256 failures=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px3-xsave-fault-memory-20261010-02.001.csv](px3-xsave-fault-memory-20261010-02.001.csv), [px3-xsave-fault-memory-20261010-02.002.csv](px3-xsave-fault-memory-20261010-02.002.csv), [px3-xsave-fault-memory-20261010-02.003.csv](px3-xsave-fault-memory-20261010-02.003.csv).
