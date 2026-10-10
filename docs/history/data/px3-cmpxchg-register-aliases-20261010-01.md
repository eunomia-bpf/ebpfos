# px3-cmpxchg-register-aliases-20261010-01

Recorded 2026-10-10 from `results/px3-cmpxchg-register-aliases-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 cmpxchg register aliases 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-cmpxchg-register-aliases-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-cmpxchg-register-aliases-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-cmpxchg-register-aliases-20261010-01/audit-summary.json.gz`: totals_by_invocation.1.mismatches=288
- `px3-cmpxchg-register-aliases-20261010-01/audit-summary.json.gz`: totals_by_invocation.1.failed32_destination_clears=0
- `px3-cmpxchg-register-aliases-20261010-01/linux-console.log.gz`: insmod: can't insert '/probe.ko': Invalid argument
- `px3-cmpxchg-register-aliases-20261010-01/linux-summary.txt.gz`: PX3_EXIT=1
- `px3-cmpxchg-register-aliases-20261010-01/audit-summary.json.gz`: totals_by_invocation.1.cases=512
- `px3-cmpxchg-register-aliases-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.129306] PX3_CXREG_TAIL context=1 width=64 form=3 mode=7 trial=1 value_errors=0 flag_errors=0 elapsed=40 wait_ns=526320 context_errors=0 timeout=0
- `px3-cmpxchg-register-aliases-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.129308] PX3_CXREG_RESULT cases=512 interrupts=256 successes=224 mismatches=288 failed32_destination_clears=0 failed32_accumulator_clears=72 failures=72
- `px3-cmpxchg-register-aliases-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.139829] busybox (74) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 17 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-cmpxchg-register-aliases-20261010-01.001.csv](px3-cmpxchg-register-aliases-20261010-01.001.csv), [px3-cmpxchg-register-aliases-20261010-01.002.csv](px3-cmpxchg-register-aliases-20261010-01.002.csv), [px3-cmpxchg-register-aliases-20261010-01.003.csv](px3-cmpxchg-register-aliases-20261010-01.003.csv), [px3-cmpxchg-register-aliases-20261010-01.004.csv](px3-cmpxchg-register-aliases-20261010-01.004.csv), [px3-cmpxchg-register-aliases-20261010-01.005.csv](px3-cmpxchg-register-aliases-20261010-01.005.csv).
