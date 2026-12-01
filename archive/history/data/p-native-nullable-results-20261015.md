# p-native-nullable-results-20261015

Recorded 2026-10-10 from `results/p-native-nullable-results-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-nullable-results-20261015.md](../../../experiments/p-asm-files/native-nullable-results-20261015.md):

> Raw `results/p-native-nullable-results-20261015/` contains the actual KVM run,
> compressed source/tools/selected caller outputs, 18-root first-stop census and
> refused export attempts. An initial mixed live-source/frozen-header build fails;
> the final pair uses one committed tree plus only this rule. The generic family
> covers 3,072 alias cases and 2,048 NULL inputs; no BPF or controlled Linux-entry execution.
> WK retired the borrowed prepared module after these checks; its listed hash is
> the prior committed reference. The selected paired inputs remain archived with
> independently measured hashes.
> WK: compiler plus existing `abi-bulk/image` (SHA5b663475275d),
> `native-abi-bulk-20261015.def`; WK owns admission and all larger batches.

Recorded command/input/tool observations:

- `p-native-nullable-results-20261015/nullable-result-family/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-nullable-results-20261015/family.json.gz`: mismatches=0
- `p-native-nullable-results-20261015/nullable-result-family/family.txt.gz`: nullable_argument_result_pairs=8192 mismatches=0 aliases=3072 null_inputs=2048
- `p-native-nullable-results-20261015/nullable-result-family.serial.log.gz`: SeaBIOS (version 1.16.3-debian-1.16.3-2)
- `p-native-nullable-results-20261015/nullable-result-family.serial.log.gz`: iPXE (https://ipxe.org) 00:03.0 CA00 PCI2.10 PnP PMM+3EFCADD0+3EF0ADD0 CA00
- `p-native-nullable-results-20261015/nullable-result-family.serial.log.gz`: Press Ctrl-B to configure iPXE (PCI 00:03.0)...
- `p-native-nullable-results-20261015/lowered-after/10743/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/types.so", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/abi.so", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/arg-packets.so", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/subprograms.so", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/fences.so", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-integers,ebpfos-btf-object-types,ebpfos-abi-debug,eb
- `p-native-nullable-results-20261015/lowered-after/10743/types.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":31,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":9,"import_prototypes":2,"indexed_object_arguments":0,"initializer_witnesses":0,"instruction_reader_contracts":0,"integer_pointer_values":5,"koperation_pointer_results":2,"loop_pointer_values":1,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":54,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_po
- `p-native-nullable-results-20261015/lowered-after/10743/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/loop-counts.so", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/sections.so", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/clamp.so", "-load-pass-plugin=/tmp/p-native-nullable-results-20261015/compiler-after/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-nullable-results-20261015/lowered-after/10743/native.bc", "-o", "/tmp/p-native-nullable-results-20261015/lowered-after/10743/idioms.bc"],

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 46 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-nullable-results-20261015.001.csv](p-native-nullable-results-20261015.001.csv).
