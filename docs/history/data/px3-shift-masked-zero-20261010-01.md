# px3-shift-masked-zero-20261010-01

Recorded 2026-10-10 from `results/px3-shift-masked-zero-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/proto/shift-masked-zero/README.md](../../../experiments/proto/shift-masked-zero/README.md).

Recorded command/input/tool observations:

- `px3-shift-masked-zero-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-shift-masked-zero-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-shift-masked-zero-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.511455] PX3_SHIFT_RESULT cases=1728 interrupts=864 zero_effective=480 zero32=288 zero64=192 zero_upper_cleared=288 zero_full_retained=192 one_effective=480 failures=0
- `px3-shift-masked-zero-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-shift-masked-zero-20261010-01/audit-summary.json.gz`: counts.cases=1728
- `px3-shift-masked-zero-20261010-01/audit-summary.json.gz`: counts.interrupts=864
- `px3-shift-masked-zero-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.511361] PX3_SHIFT_CASE context=1 kind=2 width=64 count_slot=8 count=255 effective=63 mode=3 trial=3 task_cpu=1 task_pc=1 cpu=1 pc=65538 hard=65536 irq_disabled=1 pf_disabled=0 cpu_after=1 pc_after=65538 hard_after=65536 irq_after=1 pf_after=0 initial=18446744073709551615 initial_arithmetic=64 armed_arithmetic=64 output=18446744073709551615 returned_arithmetic=149 expected_low=18446744073709551615 expected_output=18446744073709551615 flag_mask=197 expected_arithmetic=133 value_errors=0 flag_errors=0 upper_cleared=0 full_retained=1 elapsed_ns=40 wait_ns=532820 context_errors=0 timeout=0
- `px3-shift-masked-zero-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.511902] busybox (75) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-shift-masked-zero-20261010-01.001.csv](px3-shift-masked-zero-20261010-01.001.csv), [px3-shift-masked-zero-20261010-01.002.csv](px3-shift-masked-zero-20261010-01.002.csv), [px3-shift-masked-zero-20261010-01.003.csv](px3-shift-masked-zero-20261010-01.003.csv), [px3-shift-masked-zero-20261010-01.004.csv](px3-shift-masked-zero-20261010-01.004.csv), [px3-shift-masked-zero-20261010-01.005.csv](px3-shift-masked-zero-20261010-01.005.csv), [px3-shift-masked-zero-20261010-01.006.csv](px3-shift-masked-zero-20261010-01.006.csv), [px3-shift-masked-zero-20261010-01.007.csv](px3-shift-masked-zero-20261010-01.007.csv), [px3-shift-masked-zero-20261010-01.008.csv](px3-shift-masked-zero-20261010-01.008.csv).
