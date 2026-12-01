# px3-cmpxchg-readonly-mismatch-20261010-01

Recorded 2026-10-10 from `results/px3-cmpxchg-readonly-mismatch-20261010-01`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

This native KVM control compares 8-byte and aligned 16-byte compare/exchange on writable and read-only aliases of live mapped storage, with matching and mismatching expected words, in task and actual hard-timer contexts. Ordinary reads work through the read-only alias, but both matching and mismatching exchanges fault there and recover through the exception path. Writable mismatch controls return old memory words; faulted comparisons preserve the input expected words. Memory contents alone therefore do not identify a normal comparison failure. The CSV retains alias/memory/register words, recovered fault/error fields, context, guards and timings. The guest reports no expected-outcome failures. This supplies no BPF admission, concurrent atomicity or general user-copy/exception proof; timings include wrapper and fault recovery.

Recorded command/input/tool observations:

- `px3-cmpxchg-readonly-mismatch-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-cmpxchg-readonly-mismatch-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-cmpxchg-readonly-mismatch-20261010-01/probe-disassembly.log.gz`: /workspaces/repository/results/px3-cmpxchg-readonly-mismatch-20261010-01/build-6rb9fvu3/module/probe.o:     file format elf64-x86-64
- `px3-cmpxchg-readonly-mismatch-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-cmpxchg-readonly-mismatch-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.344942] PX3_CXRO_CASE context=1 width=16 mode=3 trial=31 readonly=1 alignment=0 task_cpu=1 task_pc=1 cpu=1 pc=65537 hard=65536 irq_disabled=1 pf_disabled=0 cpu_after=1 pc_after=65537 hard_after=65536 irq_after=1 pf_after=0 read_lo=7277816997830721567 read_hi=7349874591868649503 old_lo=7277816997830721567 old_hi=7349874591868649503 input_lo=7277816997830721566 input_hi=7349874591868649502 output_lo=7277816997830721566 output_hi=7349874591868649502 new_lo=8430738502437568543 new_hi=8502796096475496479 memory_lo=7277816997830721567 memory_hi=7349874591868649503 alias_lo=7277816997830721567 alias_hi=7349874591868649503 fault=1 su
- `px3-cmpxchg-readonly-mismatch-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.344948] PX3_CXRO_RESULT cases=512 interrupts=256 faults=256 exchanges=128 mismatches=128 failures=0
- `px3-cmpxchg-readonly-mismatch-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.404068] busybox (76) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-cmpxchg-readonly-mismatch-20261010-01.001.csv](px3-cmpxchg-readonly-mismatch-20261010-01.001.csv), [px3-cmpxchg-readonly-mismatch-20261010-01.002.csv](px3-cmpxchg-readonly-mismatch-20261010-01.002.csv), [px3-cmpxchg-readonly-mismatch-20261010-01.003.csv](px3-cmpxchg-readonly-mismatch-20261010-01.003.csv).
