# px3-parallel-bit-roundtrips-20261010-01

Recorded 2026-10-10 from `results/px3-parallel-bit-roundtrips-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/proto/parallel-bit-roundtrips/README.md](../../../experiments/proto/parallel-bit-roundtrips/README.md).

Recorded command/input/tool observations:

- `px3-parallel-bit-roundtrips-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-parallel-bit-roundtrips-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-parallel-bit-roundtrips-20261010-01/audit-summary.json.gz`: totals.failures=0
- `px3-parallel-bit-roundtrips-20261010-01/probe-disassembly.log.gz`: d8a: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-parallel-bit-roundtrips-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-parallel-bit-roundtrips-20261010-01/audit-summary.json.gz`: totals.cases=384
- `px3-parallel-bit-roundtrips-20261010-01/audit-summary.json.gz`: totals.interrupts=192
- `px3-parallel-bit-roundtrips-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.743437] PX3_BITS_TAIL context=1 width=64 mode=5 mask_slot=7 trial=1 armed0=64 armed1=64 armed2=64 armed3=64 returned0=64 returned1=64 returned2=64 returned3=64 elapsed0=120 elapsed1=120 elapsed2=220 elapsed3=220 value_errors=0 flag_errors=0 source_errors=0 wait_ns=531630 context_errors=0 timeout=0
- `px3-parallel-bit-roundtrips-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.743440] PX3_BITS_RESULT cases=384 interrupts=192 scatter_losses=224 gather_losses=232 zero_results_with_zf_clear=332 nonzero_results_with_zf_set=436 failures=0
- `px3-parallel-bit-roundtrips-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.744334] busybox (74) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-parallel-bit-roundtrips-20261010-01.001.csv](px3-parallel-bit-roundtrips-20261010-01.001.csv), [px3-parallel-bit-roundtrips-20261010-01.002.csv](px3-parallel-bit-roundtrips-20261010-01.002.csv), [px3-parallel-bit-roundtrips-20261010-01.003.csv](px3-parallel-bit-roundtrips-20261010-01.003.csv).
