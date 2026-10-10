# v-sret-results-20261010.tar.gz

Recorded 2026-10-10 from `results/v-sret-results-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/INTEGER-SRET-ABI-20261010.md](../../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md):

> Canonical stock/native Linux 7.1.8 #10; separate eBPF execution on Linux
> 7.1.8-00303-g48cdc9785170 #108. LLVM 18.1.3/BPF v3; verifier rules and limits
> unchanged. No full-image run or RTC execution was performed by this lane.
> Key CSV. Raw:
> `results/v-sret-results-20261010.tar.gz`, including stock logs, both sampled
> corpora, build failures, corrected recipes and host diagnostics. Archive hash
> and size are in the CSV; canonical IR/BTF/images remain referenced in place.

Recorded command/input/tool observations:

- `v-sret-results-20261010/host-register-results/after.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !12, splitDebugInlining: false, nameTableKind: None)
- `v-sret-results-20261010/host-register-results/after.log`: !19 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-sret-results-20261010/host-register-results/before.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !12, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-sret-results-20261010/12835-after-types.log`: LLVM ERROR: Could not load library '/workspaces/repository/.build/v-sret-results-20261010/abi-current.so': /workspaces/repository/.build/v-sret-results-20261010/abi-current.so: cannot open shared object file: No such file or directory
- `v-sret-results-20261010/12835-before-codegen.log`: error: <unknown>:0:0: in function build_open_how void (ptr, i32, i16): aggregate returns are not supported
- `v-sret-results-20261010/12835-after-final-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-sret-results-20261010/host-sret-linked/wrong-extent.log`: void_result_abi shared
- `v-sret-results-20261010/host-sret-linked.log`: {"integer_sret_sizes": [24, 36], "native_abi_unchanged": true, "idempotent": true, "exclusions": ["wrong-extent", "capture", "read-result", "no-debug", "pointer", "floating", "escaped"], "matching_link": 1, "incompatible_link_rejected": 1, "parameter_indices_shifted": true, "stock_admission_claim": false}
- `v-sret-results-20261010/host-sret.log`: subprocess.CalledProcessError: Command '['opt-18', '-mtriple=bpf', '-load-pass-plugin=/workspaces/repository/.build/v-sret-results-20261010/abi-current.so', '-passes=ebpfos-abi-debug,verify', 'results/v-sret-results-20261010/host-sret/no-debug.ll', '-o', 'results/v-sret-results-20261010/host-sret/no-debug.bc']' returned non-zero exit status 1.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 559 regular files and read 233 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-sret-results-20261010.tar.gz.001.csv](v-sret-results-20261010.tar.gz.001.csv).
