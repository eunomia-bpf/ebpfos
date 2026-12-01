# p-native-data-20261015

Recorded 2026-10-10 from `results/p-native-data-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-data-20261015.md](../../../experiments/p-asm-files/native-data-20261015.md):

> Compressed raw: `results/p-native-data-20261015/`, including withdrawn sidecar attempts, missing snapshot/header attempts, initial FENTRY codegen failure and the load harness’s misnamed result file (guest complete; loader JSON/verifier succeed). Family execution covers C linkage; original caller admission remains WK’s measurement.

Recorded command/input/tool observations:

- `p-native-data-20261015/data-read-codegen.log.gz`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/p-native-data-20261015/data-read-bound.bc -o /tmp/p-native-data-20261015/data-read.o
- `p-native-data-20261015/registry-and-data-descriptions/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-data-20261015/lowered-after-sidecar/12647/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/types.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/abi.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/subprograms.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so -load-pass-plugin=/wor

Observed results (source statements, including failed attempts):

- `p-native-data-20261015/retained-types-build-image-missing-header.log.gz`: /tmp/p-native-data-20261015/source/native_set/data_descriptions.h:3:10: fatal error: '../btf_debug_types.h' file not found
- `p-native-data-20261015/data-read-codegen.log.gz`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-native-data-20261015/registry-and-data-descriptions.guest.json.gz`: elapsed_seconds=7.535074353218079
- `p-native-data-20261015/retained-controls-final--controls.json.gz`: [0].status=described
- `p-native-data-20261015/retained-controls-final--controls.json.gz`: [1].status=described
- `p-native-data-20261015/registry-and-data-descriptions-final/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-data-20261015/registry-and-data-descriptions-final/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-data-20261015/registry-and-data-descriptions-final/family.log.gz`: native data descriptions: 8192 result/full-store pairs, 0 differences

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 782 regular files and read 435 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-data-20261015.001.csv](p-native-data-20261015.001.csv), [p-native-data-20261015.002.csv](p-native-data-20261015.002.csv).
