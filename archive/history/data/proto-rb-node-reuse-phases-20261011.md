# proto-rb-node-reuse-phases-20261011

Recorded 2026-10-10 from `results/proto-rb-node-reuse-phases-20261011`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto rb node reuse phases 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-rb-node-reuse-phases-20261011/corrected/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-rb-node-reuse-phases-20261011/module-build.log.gz`: probe.c:107:2: error: function declaration isn’t a prototype [-Werror=strict-prototypes]
- `proto-rb-node-reuse-phases-20261011/module-build.log.gz`: probe.c:107:2: error: function ‘get_current’ is initialized like a variable
- `proto-rb-node-reuse-phases-20261011/module-build.log.gz`: probe.c:122:11: error: lvalue required as left operand of assignment
- `proto-rb-node-reuse-phases-20261011/corrected/native/kernel.log.gz`: [    0.561160] busybox (52) used greatest stack depth: 13848 bytes left
- `proto-rb-node-reuse-phases-20261011/corrected/native/kernel.log.gz`: [    0.593946] PX_RB_REUSE_RESULT cases=732 failures=0
- `proto-rb-node-reuse-phases-20261011/corrected/native/kernel.log.gz`: [    0.594262] busybox (57) used greatest stack depth: 13488 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20,920 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-rb-node-reuse-phases-20261011.001.csv](proto-rb-node-reuse-phases-20261011.001.csv).
