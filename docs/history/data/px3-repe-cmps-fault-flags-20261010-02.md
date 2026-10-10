# px3-repe-cmps-fault-flags-20261010-02

Recorded 2026-10-10 from `results/px3-repe-cmps-fault-flags-20261010-02`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 repe cmps fault flags 20261010 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-repe-cmps-fault-flags-20261010-02/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-repe-cmps-fault-flags-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-repe-cmps-fault-flags-20261010-02/audit-summary.json.gz`: results[0].failures=0
- `px3-repe-cmps-fault-flags-20261010-02/probe-disassembly.log.gz`: 14a8: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-repe-cmps-fault-flags-20261010-02/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-repe-cmps-fault-flags-20261010-02/audit-summary.json.gz`: max_elapsed_ns=78930
- `px3-repe-cmps-fault-flags-20261010-02/guest-logs.tar.gz:kernel.log`: [    2.281708] PX3_CMPS_CASE context=1 direction=1 mode=9 trial=15 task_cpu=1 task_pc=1 cpu=1 pc=65538 hard=65536 irq_disabled=1 pf_disabled=0 cpu_after=1 pc_after=65538 hard_after=65536 irq_after=1 pf_after=0 source_input=-8 destination_input=-8 input_count=1 seed=8319119876372234240 initial_arithmetic=64 armed_arithmetic=64 returned_arithmetic=64 source_output=-8 destination_output=-8 remaining=1 source_advance=0 destination_advance=0 returned_df=1 ambient_df=0 comparisons=0 bad_words=0 source_errors=0 window_offset=0 word0=8319119876372234240 word1=8319119876372234241 word2=8319119876372234242 word3=8319119876372234243 fault=1 en
- `px3-repe-cmps-fault-flags-20261010-02/guest-logs.tar.gz:kernel.log`: [    2.281714] PX3_CMPS_RESULT cases=640 interrupts=320 faults=384 successes=256 comparisons=896 source_faults=128 destination_faults=256 both_source_faults=0 both_destination_faults=128 initial_fault_flags=192 equal_fault_flags=192 other_fault_flags=0 failures=0
- `px3-repe-cmps-fault-flags-20261010-02/guest-logs.tar.gz:kernel.log`: [    2.321748] busybox (74) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-repe-cmps-fault-flags-20261010-02.001.csv](px3-repe-cmps-fault-flags-20261010-02.001.csv), [px3-repe-cmps-fault-flags-20261010-02.002.csv](px3-repe-cmps-fault-flags-20261010-02.002.csv), [px3-repe-cmps-fault-flags-20261010-02.003.csv](px3-repe-cmps-fault-flags-20261010-02.003.csv), [px3-repe-cmps-fault-flags-20261010-02.004.csv](px3-repe-cmps-fault-flags-20261010-02.004.csv), [px3-repe-cmps-fault-flags-20261010-02.005.csv](px3-repe-cmps-fault-flags-20261010-02.005.csv).
