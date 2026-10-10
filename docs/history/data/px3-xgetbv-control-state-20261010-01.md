# px3-xgetbv-control-state-20261010-01

Recorded 2026-10-10 from `results/px3-xgetbv-control-state-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 xgetbv control state 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-xgetbv-control-state-20261010-01/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-xgetbv-control-state-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-xgetbv-control-state-20261010-01/audit-summary.json.gz`: totals.failures=0
- `px3-xgetbv-control-state-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.935582] PX3_XGETBV_RESULT cases=256 interrupts=128 ud_cases=128 gp_cases=64 successes=64 failures=0
- `px3-xgetbv-control-state-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-xgetbv-control-state-20261010-01/audit-summary.json.gz`: totals.cases=256
- `px3-xgetbv-control-state-20261010-01/audit-summary.json.gz`: totals.interrupts=128
- `px3-xgetbv-control-state-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.935385] PX3_XGETBV_TAIL mode=1 dirty=1 context=1 slot=3 trial=7 cr4_before=3477232 cr4_test=3215088 cr4_installed=3215088 cr4_restored=3477232 cr4_after=3477232 xcr0_after=7 armed=2 returned=2 value_errors=0 flag_errors=0 elapsed_ns=56020 wait_ns=606620 context_errors=0 timeout=0
- `px3-xgetbv-control-state-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.936880] busybox (73) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px3-xgetbv-control-state-20261010-01.001.csv](px3-xgetbv-control-state-20261010-01.001.csv), [px3-xgetbv-control-state-20261010-01.002.csv](px3-xgetbv-control-state-20261010-01.002.csv).
