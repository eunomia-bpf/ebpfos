# p-discarded-native-result-20261014

Recorded 2026-10-10 from `results/p-discarded-native-result-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/discarded-native-result-20261014.md](../../../experiments/p-asm-files/discarded-native-result-20261014.md):

> Six original source bodies compare unchanged. Both compiler arms use frozen
> 140dbc3c1 plus the previously landed split-record rule, the same5,622-ID image
> and `native-record-abi-20261014.def`. Only extraction/result binding differs.
> KVM compares generic native C with rewritten calls and their state effects;
> no native-entry test, BPF execution or original caller admission is claimed.
> No image, KOperation, verifier rule/budget or canonical-data copy is added.
> Compressed commands, compiler products, source checks,16 controls and KVM raw:
> `results/p-discarded-native-result-20261014/`. The initial Python launch shadows
> `types` with `types.so`; `python3 -P` launches the same family successfully.
> A standalone extractor also required the shared header to include Dwarf.h.

Recorded command/input/tool observations:

- `p-discarded-native-result-20261014/ignored-result-family/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-discarded-native-result-20261014/lowered-after/19609/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/types.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/abi.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/subprograms.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so -load-pass-plugin=
- `p-discarded-native-result-20261014/lowered-after/4550/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/types.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/abi.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/subprograms.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so -load-pass-plugin=/

Observed results (source statements, including failed attempts):

- `p-discarded-native-result-20261014/retained-controls-build.log.gz`: tools/componentizer/native_set/test_discarded_scalar_results.cpp:75:24: error: no matching constructor for initialization of 'ebpfos::ImageTypes'
- `p-discarded-native-result-20261014/launch-shadowing.log.gz`: ImportError: dynamic module does not define module export function (PyInit_types)
- `p-discarded-native-result-20261014/retained-controls-build.log.gz`: 1 error generated.
- `p-discarded-native-result-20261014/retained-controls.log.gz`: 16 controls passed
- `p-discarded-native-result-20261014/lowered-after/10594/types.gz`: LLVM ERROR: unresolved indirect call target set before BPF code generation
- `p-discarded-native-result-20261014/lowered-after/10594/types.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":24,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":6,"import_prototypes":5,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":1,"koperation_pointer_results":1,"loop_pointer_values":1,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":45,"prototypes":0,"read_chain_loads":5,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_ad
- `p-discarded-native-result-20261014/lowered-after/10594/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-discarded-native-result-20261014/lowered-after/10594/native.bc", "-o", "/tmp/p-discarded-nati

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 106 regular files and read 71 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-discarded-native-result-20261014/retained-controls.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-discarded-native-result-20261014.001.csv](p-discarded-native-result-20261014.001.csv), [p-discarded-native-result-20261014.002.csv](p-discarded-native-result-20261014.002.csv), [p-discarded-native-result-20261014.003.csv](p-discarded-native-result-20261014.003.csv), [p-discarded-native-result-20261014.004.csv](p-discarded-native-result-20261014.004.csv).
