# px3-invlpg-completion-order-20261010-01

Recorded 2026-10-10 from `results/px3-invlpg-completion-order-20261010-01`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 invlpg completion order 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px3-invlpg-completion-order-20261010-01/linux-console.log.gz`: Booting from ROM...
[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-invlpg-completion-order-20261010-01/probe-disassembly.log.gz`: 60e: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-invlpg-completion-order-20261010-01/probe-disassembly.log.gz`: 6c8: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-invlpg-completion-order-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-invlpg-completion-order-20261010-01/linux-summary.txt`: PX3_EXIT=0
- `px3-invlpg-completion-order-20261010-01/build.log.gz`: 60e: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-invlpg-completion-order-20261010-01/build.log.gz`: 6c8: R_X86_64_PLT32	__stack_chk_fail-0x4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The now-published [experiment analysis](../../../experiments/proto/archive/native-abi/invlpg-completion-order/README.md) and [measurements](../../../experiments/proto/archive/native-abi/invlpg-completion-order/measurements.csv) compare native old-page store visibility when INVLPG precedes or follows streaming stores and when SFENCE is explicit. Stores followed by INVLPG publish clean observations in this control; moving INVLPG before those stores exposes stale observations, as does unfenced publication. Both pages remain allocated throughout. This is native KVM evidence about instruction ordering on the measured machine, not BPF admission, page reclamation or a universal ordering proof.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-invlpg-completion-order-20261010-01.001.csv](px3-invlpg-completion-order-20261010-01.001.csv).
