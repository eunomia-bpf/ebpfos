# sc-native-assembly-order-20261013

Recorded 2026-10-10 from `results/sc-native-assembly-order-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-ASSEMBLY-ORDER-20261013.md](../../archive/experiments/sc-static-calls/NATIVE-ASSEMBLY-ORDER-20261013.md):

> Raw: `results/sc-native-assembly-order-20261013/`; key CSV. LLVM 18.1.3; original ELF SHA256 `6fd788c7198253fb35302a571326f4990274b97eafbde2c6642ad769b7c7a0c4`. Inputs are read in place or streamed; no canonical image, IR or BTF is copied. Compressed raw includes scoped IR, source/build snapshots, commands, logs and failed setup attempts. Existing initializer deferral and inventory refusal remain. SC’s three prior admission losses still require their unavailable bindings; this preparation repair supplies no recovery claim. WK alone measures the containing whole-image delta.

Recorded command/input/tool observations:

- `sc-native-assembly-order-20261013/nop-before.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=.build/sc-native-assembly-order-20261013/before.so -passes=ebpfos-asm-file-batch,verify .build/sc-native-assembly-order-20261013/nop-native.bc -o .build/sc-native-assembly-order-20261013/nop-before.bc

Observed results (source statements, including failed attempts):

- `sc-native-assembly-order-20261013/nop-before-image.json.gz`: functions[0].abi_failure=
- `sc-native-assembly-order-20261013/nop-before-image.json.gz`: functions[0].decode_failure=
- `sc-native-assembly-order-20261013/nop-before-image.json.gz`: functions[0].failure=
- `sc-native-assembly-order-20261013/before-controls.log.gz`: FAILED (failures=1)
- `sc-native-assembly-order-20261013/build-before.log.gz`: .build/sc-native-assembly-order-20261013/src/componentizer/plan/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `sc-native-assembly-order-20261013/build-before.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 41 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-assembly-order-20261013.001.csv](sc-native-assembly-order-20261013.001.csv).
