# p-narrow-exchange-contract-20261011

Recorded 2026-10-10 from `results/p-narrow-exchange-contract-20261011`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p narrow exchange contract 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-narrow-exchange-contract-20261011/compiler-build-1.log`: /workspaces/repository/.build/p-narrow-exchange-contract-20261011/compiler-source/tools/componentizer/idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `p-narrow-exchange-contract-20261011/kernel-build.log`: 500 | st  a168t | i#c  d_e_failnwea y_s__aicnqluiinree sc_lcatsxs__l#o#c_kn(a.m.e.#)# __t_ cctlxa_sbst_f#_#a_cnqaumier##_constructor(_type *l) \
- `p-narrow-exchange-contract-20261011/compiler-build-1.log`: 1 error generated.
- `p-narrow-exchange-contract-20261011/scoped-baseline/compile/9829/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-narrow-exchange-contract-20261011/wk-tools/types.so", "-load-pass-plugin=/workspaces/repository/.build/p-narrow-exchange-contract-20261011/wk-tools/abi.so", "-load-pass-plugin=/workspaces/repository/.build/p-narrow-exchange-contract-20261011/wk-tools/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/p-narrow-exchange-contract-20261011/wk-tools/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/p-narrow-exchange-contract-20261011/wk-tools/fences.so", "-load-pass-plugin=/workspaces/repository/.build/p-narrow-exchange-contract-20261011
- `p-narrow-exchange-contract-20261011/scoped-baseline/compile/9829/types.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":25,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":1,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":16,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-narrow-exchange-contract-20261011/scoped-baseline/compile/9829/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-narrow-exchange-contract-20261011/wk-tools/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-narrow-exchange-contract-20261011/wk-tools/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-narrow-exchange-contract-20261011/wk-tools/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/p-narrow-exchange-contract-20261011/9829.bc", "-o", "/workspaces/repository/.build/p-narrow-exchange-contract-20261011/baseline-llvm/9829/idioms.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-narrow-exchange-contract-20261011.001.csv](p-narrow-exchange-contract-20261011.001.csv).
