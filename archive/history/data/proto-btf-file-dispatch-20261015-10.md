# proto-btf-file-dispatch-20261015-10

Recorded 2026-10-10 from `results/proto-btf-file-dispatch-20261015-10`. Run date 2026-10-15 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/dispatch/btf-checked-file-dispatch/README.md](../../../experiments/proto/archive/dispatch/btf-checked-file-dispatch/README.md):

> Short analysis, measurements,
> all comparisons, source sites,
> entry shapes, attempts.
> Raw: `results/proto-btf-file-dispatch-20261015-01/` through `-10/`, compressed.
>
> ```sh
> python3 experiments/proto/archive/dispatch/btf-checked-file-dispatch/run.py \
>   --guard-raw results/proto-btf-file-dispatch-20261015-10 --out results/<fresh>
> python3 experiments/proto/archive/dispatch/btf-checked-file-dispatch/report.py --raw results/<fresh>
> ```

Recorded command/input/tool observations:

- `proto-btf-file-dispatch-20261015-10/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-btf-file-dispatch-20261015-10/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-btf-file-dispatch-20261015-10/module-disassembly.log.gz`: 48e: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-btf-file-dispatch-20261015-10/module-disassembly.log.gz`: 60b: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-btf-file-dispatch-20261015-10/report.log.gz`: {"native": 96, "matches": 96, "refusals": 288, "errors": 0, "processed": 86, "measurements": [{"site": 0, "field": "read", "native_target": "generic_read_dir", "native_cases": 32, "compiled_matches": 32, "wrong_type_refusals": 32, "interior_refusals": 32, "null_refusals": 32, "native_median_ns": 40.0, "dispatch_median_ns": 4545880.0, "processed": "86", "limit": "1000000"}, {"site": 1, "field": "llseek", "native_target": "dcache_dir_lseek", "native_cases": 32, "compiled_matches": 32, "wrong_type_refusals": 32, "interior_refusals": 32, "null_refusals": 32, "native_median_ns": 70.0, "dispatch_median_ns": 4554640.0, "processed": "86", "
- `proto-btf-file-dispatch-20261015-10/native-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-btf-file-dispatch-20261015-10/native-serial.log.gz`: PROTO_RESULTS_END
- `proto-btf-file-dispatch-20261015-10/native/kernel.log.gz`: [    1.414534] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-btf-file-dispatch-20261015-10/native/kernel.log.gz`: [    1.425318] busybox (71) used greatest stack depth: 13352 bytes left
- `proto-btf-file-dispatch-20261015-10/native/kernel.log.gz`: [    1.430237] busybox (72) used greatest stack depth: 13208 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 51 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-btf-file-dispatch-20261015-10.001.csv](proto-btf-file-dispatch-20261015-10.001.csv).
