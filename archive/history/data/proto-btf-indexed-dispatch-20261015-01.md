# proto-btf-indexed-dispatch-20261015-01

Recorded 2026-10-10 from `results/proto-btf-indexed-dispatch-20261015-01`. Run date 2026-10-15 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/dispatch/btf-indexed-file-dispatch/README.md](../../../experiments/proto/archive/dispatch/btf-indexed-file-dispatch/README.md):

> Only permanently live core native targets are indexed here. Module unloading,
> new compiled ABI entries, BTF/type-version changes, index replacement and
> concurrent publication need their own lifetime/update protocol. Arbitrary
> BPF JIT pointers remain unaccepted. This is metadata lookup, not a code cache,
> verifier extension, whole-image admission gain or kernel replacement result.
> U's may_goto handoff is unchanged and was
> not rerun: its executed workload has zero exhaustion, while valid long inputs
> exercise the explicit timeout error policy.
>
> Short analysis, measurements,
> initialization, all cases, shape,
> attempt. Compressed raw:
> `results/proto-btf-indexed-dispatch-20261015-01/`.
>
> ```sh
> python3 experiments/proto/archive/dispatch/btf-indexed-file-dispatch/run.py --out results/<fresh>
> python3 experiments/proto/archive/dispatch/btf-indexed-file-dispatch/report.py --raw results/<fresh>
> ```

Recorded command/input/tool observations:

- `proto-btf-indexed-dispatch-20261015-01/linear/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-btf-indexed-dispatch-20261015-01/indexed/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-btf-indexed-dispatch-20261015-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-btf-indexed-dispatch-20261015-01/module-disassembly.log.gz`: 4fe: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-btf-indexed-dispatch-20261015-01/module-disassembly.log.gz`: 67b: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-btf-indexed-dispatch-20261015-01/indexed-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-btf-indexed-dispatch-20261015-01/indexed-serial.log.gz`: PROTO_RESULTS_END
- `proto-btf-indexed-dispatch-20261015-01/report.log.gz`: {"native": 96, "linear_matches": 96, "indexed_matches": 96, "refusals": 576, "errors": 0, "metadata_bytes": 48, "setup": [{"variant": "native", "entries": "3", "metadata_bytes": "48", "initialization_ns": "26749160", "indexed": "0"}, {"variant": "linear", "entries": "3", "metadata_bytes": "48", "initialization_ns": "27420320", "indexed": "0"}, {"variant": "indexed", "entries": "3", "metadata_bytes": "48", "initialization_ns": "21973750", "indexed": "1"}], "measurements": [{"variant": "native", "site": 0, "field": "read", "cases": 32, "median_ns": 40.0, "minimum_ns": 30, "maximum_ns": 630, "refusals": 0, "processed": "", "limit": ""}
- `proto-btf-indexed-dispatch-20261015-01/native/kernel.log.gz`: [    1.624987] busybox (70) used greatest stack depth: 13808 bytes left
- `proto-btf-indexed-dispatch-20261015-01/native/kernel.log.gz`: [    2.920418] busybox (84) used greatest stack depth: 13800 bytes left
- `proto-btf-indexed-dispatch-20261015-01/native/kernel.log.gz`: [    3.694529] control (85) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 66 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-btf-indexed-dispatch-20261015-01.001.csv](proto-btf-indexed-dispatch-20261015-01.001.csv).
