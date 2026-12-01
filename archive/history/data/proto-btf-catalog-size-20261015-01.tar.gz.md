# proto-btf-catalog-size-20261015-01.tar.gz

Recorded 2026-10-10 from `results/proto-btf-catalog-size-20261015-01.tar.gz`. Run date 2026-10-15 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/dispatch/btf-dispatch-catalog-size/README.md](../../../experiments/proto/archive/dispatch/btf-dispatch-catalog-size/README.md):

> Short analysis, measurements,
> construction, accepted functions,
> all cases, shape, attempt.
> Compressed raw: `results/proto-btf-catalog-size-20261015-01/`.

Recorded command/input/tool observations:

- `proto-btf-catalog-size-20261015-01/index64/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-btf-catalog-size-20261015-01/index3/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-btf-catalog-size-20261015-01/index512/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-btf-catalog-size-20261015-01/module-disassembly.log.gz`: 4fe: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-btf-catalog-size-20261015-01/module-disassembly.log.gz`: 59b: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-btf-catalog-size-20261015-01/index512-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-btf-catalog-size-20261015-01/index512-serial.log.gz`: PROTO_RESULTS_END
- `proto-btf-catalog-size-20261015-01/index64-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-btf-catalog-size-20261015-01/native/kernel.log.gz`: [    2.309666] busybox (77) used greatest stack depth: 13840 bytes left
- `proto-btf-catalog-size-20261015-01/native/kernel.log.gz`: [    2.687824] busybox (79) used greatest stack depth: 13808 bytes left
- `proto-btf-catalog-size-20261015-01/native/kernel.log.gz`: [    3.374610] busybox (84) used greatest stack depth: 13320 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-btf-catalog-size-20261015-01.tar.gz.001.csv](proto-btf-catalog-size-20261015-01.tar.gz.001.csv).
