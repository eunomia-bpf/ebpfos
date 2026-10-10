# px3-interrupt-direction-flag-20261010-02

Recorded 2026-10-10 from `results/px3-interrupt-direction-flag-20261010-02`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 interrupt direction flag 20261010 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-interrupt-direction-flag-20261010-02/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-interrupt-direction-flag-20261010-02/guest-logs-recovered.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-interrupt-direction-flag-20261010-02/guest-logs-recovered.tar.gz:kernel.log`: [    1.320129] PX3_DF_RESULT trials=128 interrupts=128 forward_copies=128 restored_set=64 failures=0
- `px3-interrupt-direction-flag-20261010-02/archive-recovery.json.gz`: original_error=Error:Incorrect padding
- `px3-interrupt-direction-flag-20261010-02/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-interrupt-direction-flag-20261010-02/guest-logs-recovered.tar.gz:cpu.log`: bugs		: sysret_ss_attrs spectre_v1 spectre_v2 spec_store_bypass retbleed smt_rsb ibpb_no_ret spectre_v2_user
- `px3-interrupt-direction-flag-20261010-02/guest-logs-recovered.tar.gz:kernel.log`: [    1.115145] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px3-interrupt-direction-flag-20261010-02/guest-logs-recovered.tar.gz:kernel.log`: [    1.320651] busybox (74) used greatest stack depth: 13352 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-interrupt-direction-flag-20261010-02.001.csv](px3-interrupt-direction-flag-20261010-02.001.csv).
