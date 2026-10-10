# px3-rep-movs-fault-side-20261010-01

Recorded 2026-10-10 from `results/px3-rep-movs-fault-side-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 rep movs fault side 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-rep-movs-fault-side-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-rep-movs-fault-side-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-rep-movs-fault-side-20261010-01/probe-disassembly.log.gz`: 12c8: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-rep-movs-fault-side-20261010-01/probe-disassembly.log.gz`: 347: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-rep-movs-fault-side-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-rep-movs-fault-side-20261010-01/audit-summary.json.gz`: record_counts.setup=1
- `px3-rep-movs-fault-side-20261010-01/audit-summary.json.gz`: record_counts.case=512
- `px3-rep-movs-fault-side-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.110715] PX3_MOVS_CASE context=1 direction=1 mode=7 trial=15 task_cpu=1 task_pc=1 cpu=1 pc=65538 hard=65536 irq_disabled=1 pf_disabled=0 cpu_after=1 pc_after=65538 hard_after=65536 irq_after=1 pf_after=0 source_input=88 destination_input=-8 input_count=1 seed=8319119876372234240 source_output=88 destination_output=-8 remaining=1 source_advance=0 destination_advance=0 returned_df=1 ambient_df=0 changed_words=0 bad_words=0 source_errors=0 window_offset=0 word0=11936128518282651045 word1=11936128518282651045 word2=11936128518282651045 word3=11936128518282651045 fault=1 entries=1 fault_side=2 pf_error=2 fault_offset=-8 frame_sourc
- `px3-rep-movs-fault-side-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.110721] PX3_MOVS_RESULT cases=512 interrupts=256 faults=384 successes=128 stores=640 source_faults=256 destination_faults=128 both_source_faults=128 both_destination_faults=0 failures=0
- `px3-rep-movs-fault-side-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.150640] busybox (73) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-rep-movs-fault-side-20261010-01.001.csv](px3-rep-movs-fault-side-20261010-01.001.csv), [px3-rep-movs-fault-side-20261010-01.002.csv](px3-rep-movs-fault-side-20261010-01.002.csv), [px3-rep-movs-fault-side-20261010-01.003.csv](px3-rep-movs-fault-side-20261010-01.003.csv), [px3-rep-movs-fault-side-20261010-01.004.csv](px3-rep-movs-fault-side-20261010-01.004.csv).
