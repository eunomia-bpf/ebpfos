# p-typed-store-asm-20261010

Recorded 2026-10-10 from `results/p-typed-store-asm-20261010`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p typed store asm 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-typed-store-asm-20261010/rebind-first.log`: TypeError: invoke() got an unexpected keyword argument 'input'
- `p-typed-store-asm-20261010/previous-rows.json`: [0].failed_subprogram=null
- `p-typed-store-asm-20261010/rebind-first.log`: rc,text=w.invoke(['opt-18','-load-pass-plugin='+str(b/'kop-bindings.so'),'-load-pass-plugin='+str(b/'asm-files.so'),'-passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify','-disable-output',w.CANONICAL/'linked-ir.bc'],r/'assembly.gz',env=env,input=image)
- `p-typed-store-asm-20261010/previous-rows.json`: [0].admitted=false
- `p-typed-store-asm-20261010/compile/6/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-typed-store-asm-20261010/types.so", "-load-pass-plugin=/workspaces/repository/.build/p-typed-store-asm-20261010/abi.so", "-load-pass-plugin=/workspaces/repository/.build/p-typed-store-asm-20261010/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/p-typed-store-asm-20261010/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/p-typed-store-asm-20261010/fences.so", "-load-pass-plugin=/workspaces/repository/.build/p-typed-store-asm-20261010/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-integers,ebpfos-btf-types,ebpfos-abi-deb
- `p-typed-store-asm-20261010/compile/6/types.gz`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":2,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-typed-store-asm-20261010/compile/6/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-typed-store-asm-20261010/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-typed-store-asm-20261010/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-typed-store-asm-20261010/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/p-typed-store-asm-20261010/selected/6.bc", "-o", "/workspaces/repository/.build/p-typed-store-asm-20261010/lower-6/idioms.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 159 regular files and read 77 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-typed-store-asm-20261010.001.csv](p-typed-store-asm-20261010.001.csv).
