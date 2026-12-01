# p-native-packet-markers-20261015

Recorded 2026-10-10 from `results/p-native-packet-markers-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-packet-markers-20261015.md](../../../experiments/p-asm-files/native-packet-markers-20261015.md):

> Both compiler arms use identical selected source, support passes and native-data
> image/definition. No new registration, image, KOperation or verifier change.
> KVM executes the generic C ABI family; original/BPF execution and the1,012-root
> admission delta remain WK's measurement. SC retains the exposed
> `mmap_action_complete` indirect stop; P retains `do_brk_flags` and the overwide
> `try_to_claim_block` binding. V retains caller/pointee contracts.
>
> Compressed raw: `results/p-native-packet-markers-20261015/`. Preliminary scalar-record
> export diagnostics and the complete ten-caller pair remain there; no image was built.

Recorded command/input/tool observations:

- `p-native-packet-markers-20261015/packet-marker-family/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-packet-markers-20261015/family.json.gz`: mismatches=0
- `p-native-packet-markers-20261015/lowered-after/12406/codegen.gz`: error: kernel-src/mm/page_alloc.c:2388:10: in function get_page_from_freelist ptr (i32, i32, ptr, ptr): 0x5df28604ca60: i64 = GlobalAddress<ptr @try_to_claim_block> 0, kernel-src/mm/page_alloc.c:2388:10 @[ kernel-src/mm/page_alloc.c:2487:10 @[ kernel-src/mm/page_alloc.c:3218:11 @[ kernel-src/mm/page_alloc.c:3403:9 @[ kernel-src/mm/page_alloc.c:3938:10 ] ] ] ] too many arguments
- `p-native-packet-markers-20261015/packet-marker-family.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2661919 (timeout)
- `p-native-packet-markers-20261015/packet-marker-family.guest.json.gz`: elapsed_seconds=8.035683577880263
- `p-native-packet-markers-20261015/lowered-after/127/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/types.so", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/abi.so", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/arg-packets.so", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/subprograms.so", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/fences.so", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-integers,ebpfos-btf-object-types,ebpfos-abi-debug,ebpfos-scalar-arg-packets,
- `p-native-packet-markers-20261015/lowered-after/127/types.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":14,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":4,"import_prototypes":7,"indexed_object_arguments":0,"initializer_witnesses":18,"instruction_reader_contracts":0,"integer_pointer_values":4,"koperation_pointer_results":1,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":3,"pointer_exchanges":0,"pointer_values":20,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_p
- `p-native-packet-markers-20261015/lowered-after/127/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/loop-counts.so", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/sections.so", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/clamp.so", "-load-pass-plugin=/tmp/p-native-register-abi-20261015/compiler-after/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-register-abi-20261015/lowered-after/127/native.bc", "-o", "/tmp/p-native-register-abi-20261015/lowered-after/127/idioms.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 106 regular files and read 63 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-packet-markers-20261015.001.csv](p-native-packet-markers-20261015.001.csv).
