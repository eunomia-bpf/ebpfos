# px3-movbe-fault-conversion-20261010-01

Recorded 2026-10-10 from `results/px3-movbe-fault-conversion-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/proto/movbe-fault-conversion/README.md](../../../experiments/proto/movbe-fault-conversion/README.md).

Recorded command/input/tool observations:

- `px3-movbe-fault-conversion-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-movbe-fault-conversion-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-movbe-fault-conversion-20261010-01/audit-summary.json.gz`: totals.failures=0
- `px3-movbe-fault-conversion-20261010-01/probe-disassembly.log.gz`: 2d4: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-movbe-fault-conversion-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-movbe-fault-conversion-20261010-01/audit-summary.json.gz`: totals.cases=288
- `px3-movbe-fault-conversion-20261010-01/audit-summary.json.gz`: totals.interrupts=144
- `px3-movbe-fault-conversion-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.623006] PX3_MOVBE_TAIL context=1 width=8 source_slot=2 pattern=3 flag_slot=1 kind=2 value_errors=0 flag_errors=0 fault_errors=0 elapsed_ns=1250 wait_ns=534840 context_errors=0 timeout=0
- `px3-movbe-fault-conversion-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.623008] PX3_MOVBE_RESULT cases=288 interrupts=144 faults=192 successes=96 unsafe_differences=40 failures=0
- `px3-movbe-fault-conversion-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.665921] busybox (76) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-movbe-fault-conversion-20261010-01.001.csv](px3-movbe-fault-conversion-20261010-01.001.csv), [px3-movbe-fault-conversion-20261010-01.002.csv](px3-movbe-fault-conversion-20261010-01.002.csv).
