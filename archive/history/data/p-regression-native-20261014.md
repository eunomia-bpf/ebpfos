# p-regression-native-20261014

Recorded 2026-10-10 from `results/p-regression-native-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-unused-formals-20261014.md](../../../experiments/p-asm-files/native-unused-formals-20261014.md):

> One owned, bounded **KVM registration-only boot** returns 0 for **1,549 IDs**;
> no native entry execution or caller admission is claimed. Availability stays
> 1,410/1,480. WK next image: `.build/p-regression-native-20261014/image`, SHA256
> `47d1931e89a356e7a79b31dbbb13a9d38df20759456201e02081ff2533407ce3`; definition:
> `experiments/p-asm-files/native-unused-formals-20261014.def`.
> Prior mutex/count exports stay. V retains live pointer/layout/extent checks;
> SC retains indirect target closure. No verifier, budget or KOperation change.

Recorded command/input/tool observations:

- `p-regression-native-20261014/regression-registration/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-regression-native-20261014/lower-baseline.log.gz`: {'function': '__send_signal_locked', 'id': '3165', 'compiled': False, 'stage': 'native-boundary', 'message': 'LLVM ERROR: native-set flush_sigqueue_mask: source ABI differs from matching-image FUNC_PROTO'}
- `p-regression-native-20261014/lower-baseline.log.gz`: {'function': 'do_sigaction', 'id': '3253', 'compiled': False, 'stage': 'native-boundary', 'message': 'LLVM ERROR: native-set flush_sigqueue_mask: source ABI differs from matching-image FUNC_PROTO'}
- `p-regression-native-20261014/export-6.log.gz`: "reason": "live source mapping, register type or removed-argument contract is unsupported",
- `p-regression-native-20261014/regression-registration.guest.json.gz`: elapsed_seconds=6.547391599975526
- `p-regression-native-20261014/generic-controls.log.gz`: "status": "PASS",
- `p-regression-native-20261014/candidate-lowered/12637/types.gz`: pointer_result_abi __kmalloc_cache_noprof
- `p-regression-native-20261014/candidate-lowered/12637/types.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":1,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-regression-native-20261014/candidate-lowered/12637/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T065004Z/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T065004Z/sections.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T065004Z/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T065004Z/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-regression-native-20261014/candidate-lowered/12637/native.bc", "-o", "/tmp/p-regression-n

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 195 regular files and read 136 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-regression-native-20261014.001.csv](p-regression-native-20261014.001.csv).
