# px3-non-temporal-completion-20261010-01

Recorded 2026-10-10 from `results/px3-non-temporal-completion-20261010-01`. Run date 2026-10-10 (name); workstream PX3; stored allocation 15,323,136 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/non-temporal-completion/README.md](../../../experiments/proto/archive/native-abi/non-temporal-completion/README.md):

> Raw: results/px3-non-temporal-completion-20261010-01/.
> Guest exit was zero. The host archive decoder initially failed with
> `Incorrect padding`: one exact `[   10.108645] reboot: Power down` notice
> interrupted a base64 line. Removing just that insertion recovers the complete
> archive with its gzip checksum passing. Original compressed console, recovered
> archive, recovery record, module/disassembly, configuration, header archive
> and build/KVM commands remain retained. No guest was rerun or record dropped.
> The adjacent measurements.csv, 91 data rows / 9,036 bytes,
> contains 15 batches, 72 samples, result, exit, original decoder error and recovery.
> This README analyzes the sole run, including its transport failure.

Recorded command/input/tool observations:

- `px3-non-temporal-completion-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-non-temporal-completion-20261010-01/probe-disassembly.log.gz`: 477: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-non-temporal-completion-20261010-01/probe-disassembly.log.gz`: 498: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-non-temporal-completion-20261010-01/build.log.gz`: 477: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-non-temporal-completion-20261010-01/build.log.gz`: 498: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-non-temporal-completion-20261010-01:artifact-counts`: regular_files=11
- `px3-non-temporal-completion-20261010-01:artifact-counts`: member_bytes=15291235

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-non-temporal-completion-20261010-01.001.csv](px3-non-temporal-completion-20261010-01.001.csv).
