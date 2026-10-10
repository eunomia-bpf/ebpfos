# px3-inc-dec-carry-consumer-20261010-01

Recorded 2026-10-10 from `results/px3-inc-dec-carry-consumer-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 inc dec carry consumer 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-inc-dec-carry-consumer-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-inc-dec-carry-consumer-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-inc-dec-carry-consumer-20261010-01/audit-summary.json.gz`: totals.failures=0
- `px3-inc-dec-carry-consumer-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.973724] PX3_UNARY_RESULT cases=256 interrupts=128 values_equal=256 cf_differences=128 receiver_differences=128 failures=0
- `px3-inc-dec-carry-consumer-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-inc-dec-carry-consumer-20261010-01/audit-summary.json.gz`: totals.cases=256
- `px3-inc-dec-carry-consumer-20261010-01/audit-summary.json.gz`: totals.interrupts=128
- `px3-inc-dec-carry-consumer-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.973134] PX3_UNARY_CASE context=1 kind=1 width=64 mode=7 trial=0 task_cpu=1 task_pc=1 cpu=1 pc=65537 hard=65536 irq_disabled=1 pf_disabled=0 cpu_after=1 pc_after=65537 hard_after=65536 irq_after=1 pf_after=0 initial=18446744073709551615 receiver_input=1311768464867721282 output=18446744073709551614 ordinary_output=18446744073709551614 receiver_output=1311768464867721283 ordinary_receiver_output=1311768464867721282 initial_arithmetic=2197 armed_arithmetic=2197 ordinary_armed=2197 returned_arithmetic=129 ordinary_arithmetic=128 expected_output=18446744073709551614 expected_arithmetic=129 ordinary_expected_arithmetic=128 expected
- `px3-inc-dec-carry-consumer-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.973670] PX3_UNARY_CASE context=1 kind=1 width=64 mode=7 trial=1 task_cpu=1 task_pc=1 cpu=1 pc=65538 hard=65536 irq_disabled=1 pf_disabled=0 cpu_after=1 pc_after=65538 hard_after=65536 irq_after=1 pf_after=0 initial=18446744073709551615 receiver_input=1311768464867721282 output=18446744073709551614 ordinary_output=18446744073709551614 receiver_output=1311768464867721282 ordinary_receiver_output=1311768464867721282 initial_arithmetic=64 armed_arithmetic=64 ordinary_armed=64 returned_arithmetic=128 ordinary_arithmetic=128 expected_output=18446744073709551614 expected_arithmetic=128 ordinary_expected_arithmetic=128 expected_recei

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-inc-dec-carry-consumer-20261010-01.001.csv](px3-inc-dec-carry-consumer-20261010-01.001.csv), [px3-inc-dec-carry-consumer-20261010-01.002.csv](px3-inc-dec-carry-consumer-20261010-01.002.csv).
