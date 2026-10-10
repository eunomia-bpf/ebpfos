# px3-bextr-start-length-domain-20261010-02

Recorded 2026-10-10 from `results/px3-bextr-start-length-domain-20261010-02`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/proto/bextr-start-length-domain/README.md](../../../experiments/proto/bextr-start-length-domain/README.md).

Recorded command/input/tool observations:

- `px3-bextr-start-length-domain-20261010-02/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-bextr-start-length-domain-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-bextr-start-length-domain-20261010-02/audit-summary.json.gz`: totals.failures=0
- `px3-bextr-start-length-domain-20261010-02/probe-disassembly.log.gz`: fb8: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-bextr-start-length-domain-20261010-02/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-bextr-start-length-domain-20261010-02/audit-summary.json.gz`: totals.cases=896
- `px3-bextr-start-length-domain-20261010-02/audit-summary.json.gz`: totals.interrupts=448
- `px3-bextr-start-length-domain-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.712575] PX3_BEXTR_TAIL context=1 width=64 mode=3 range_slot=13 control_variant=1 trial=1 initial_arithmetic=64 armed_arithmetic=64 folded_armed=64 output=0 folded_output=0 returned_arithmetic=84 folded_arithmetic=68 expected_output=0 folded_expected_output=0 expected_arithmetic=64 folded_expected_arithmetic=64 flag_mask=2113 folded_flag_mask=2241 flag_difference=0 value_difference=0 value_errors=0 flag_errors=0 source_errors=0 elapsed_ns=30 folded_elapsed_ns=40 wait_ns=528150 context_errors=0 timeout=0
- `px3-bextr-start-length-domain-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.712579] PX3_BEXTR_RESULT cases=896 interrupts=448 values_different=144 flags_different=432 same_value_flags_different=288 invalid_start_cases=384 clipped_length_cases=256 failures=0
- `px3-bextr-start-length-domain-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.713459] busybox (74) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-bextr-start-length-domain-20261010-02.001.csv](px3-bextr-start-length-domain-20261010-02.001.csv), [px3-bextr-start-length-domain-20261010-02.002.csv](px3-bextr-start-length-domain-20261010-02.002.csv), [px3-bextr-start-length-domain-20261010-02.003.csv](px3-bextr-start-length-domain-20261010-02.003.csv), [px3-bextr-start-length-domain-20261010-02.004.csv](px3-bextr-start-length-domain-20261010-02.004.csv), [px3-bextr-start-length-domain-20261010-02.005.csv](px3-bextr-start-length-domain-20261010-02.005.csv), [px3-bextr-start-length-domain-20261010-02.006.csv](px3-bextr-start-length-domain-20261010-02.006.csv), [px3-bextr-start-length-domain-20261010-02.007.csv](px3-bextr-start-length-domain-20261010-02.007.csv), [px3-bextr-start-length-domain-20261010-02.008.csv](px3-bextr-start-length-domain-20261010-02.008.csv).
