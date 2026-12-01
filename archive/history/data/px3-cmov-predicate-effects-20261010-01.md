# px3-cmov-predicate-effects-20261010-01

Recorded 2026-10-10 from `results/px3-cmov-predicate-effects-20261010-01`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

This native conditional-move predicate-control snapshot preserves the selected commands, guest diagnostics and available outcomes in its linked CSV. Interpretation remains limited to the captured instruction/input forms; it supplies no BPF compiler lowering, admission or general fault/predicate proof. The growing run stays held for complete experiment-result review before retirement. This workstream reads saved output only.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 cmov predicate effects 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-cmov-predicate-effects-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-cmov-predicate-effects-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-cmov-predicate-effects-20261010-01/probe-disassembly.log.gz`: 2e4: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-cmov-predicate-effects-20261010-01/build.log.gz`: 2e4: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-cmov-predicate-effects-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-cmov-predicate-effects-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.016701] PX3_CMOV_CASE context=1 width=8 form=1 unmapped=1 condition=1 trial=31 task_cpu=1 task_pc=1 cpu=1 pc=65537 hard=65536 irq_disabled=1 pf_disabled=0 cpu_after=1 pc_after=65537 hard_after=65536 irq_after=1 pf_after=0 before=6052837899185946655 source_value=6052837899185946655 output=6052837899185946655 source_after=6052837899185946655 fault=1 guards=0 fault_entries=1 pf_error=0 fault_address_matches=1 fault_cpu=1 fault_hard=65536 fault_irq=1 elapsed_ns=850 wait_ns=526560 context_errors=0 timeout=0
- `px3-cmov-predicate-effects-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.016724] PX3_CMOV_RESULT cases=1024 interrupts=512 faults=384 successes=640 changes=256 failures=0
- `px3-cmov-predicate-effects-20261010-01/guest-logs.tar.gz:kernel.log`: [    2.056262] busybox (74) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-cmov-predicate-effects-20261010-01.tar.gz.001.csv](px3-cmov-predicate-effects-20261010-01.tar.gz.001.csv), [px3-cmov-predicate-effects-20261010-01.tar.gz.002.csv](px3-cmov-predicate-effects-20261010-01.tar.gz.002.csv), [px3-cmov-predicate-effects-20261010-01.tar.gz.003.csv](px3-cmov-predicate-effects-20261010-01.tar.gz.003.csv), [px3-cmov-predicate-effects-20261010-01.tar.gz.004.csv](px3-cmov-predicate-effects-20261010-01.tar.gz.004.csv), [px3-cmov-predicate-effects-20261010-01.005.csv](px3-cmov-predicate-effects-20261010-01.005.csv).
