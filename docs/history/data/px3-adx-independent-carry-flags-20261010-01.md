# px3-adx-independent-carry-flags-20261010-01

Recorded 2026-10-10 from `results/px3-adx-independent-carry-flags-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 adx independent carry flags 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-adx-independent-carry-flags-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-adx-independent-carry-flags-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-adx-independent-carry-flags-20261010-01/probe-disassembly.log.gz`: c75: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-adx-independent-carry-flags-20261010-01/build.log.gz`: c75: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-adx-independent-carry-flags-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-adx-independent-carry-flags-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.451002] PX3_ADX_CASE context=1 order=1 width=64 mode=7 trial=3 task_cpu=1 task_pc=1 cpu=1 pc=65537 hard=65536 irq_disabled=1 pf_disabled=0 cpu_after=1 pc_after=65537 hard_after=65536 irq_after=1 pf_after=0 initial_x=9223372036854775808 initial_o=18446744073709551615 source_x=18446744073709551615 source_o=0 source_x_after=18446744073709551615 source_o_after=0 output_x=9223372036854775808 output_o=0 initial_arithmetic=2261 armed_arithmetic=2261 middle_arithmetic=2261 returned_arithmetic=2261 expected_x=9223372036854775808 expected_o=0 expected_middle=2261 expected_arithmetic=2261 cf_in=1 of_in=1 carry_x=1 carry_o=1 signed_overf
- `px3-adx-independent-carry-flags-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.451009] PX3_ADX_RESULT cases=256 interrupts=128 of_signed_differences=144 preserved_zf_nonzero=64 failures=0
- `px3-adx-independent-carry-flags-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.458698] busybox (75) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-adx-independent-carry-flags-20261010-01.001.csv](px3-adx-independent-carry-flags-20261010-01.001.csv), [px3-adx-independent-carry-flags-20261010-01.002.csv](px3-adx-independent-carry-flags-20261010-01.002.csv).
