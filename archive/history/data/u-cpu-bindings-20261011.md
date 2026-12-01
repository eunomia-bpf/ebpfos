# u-cpu-bindings-20261011

Recorded 2026-10-10 from `results/u-cpu-bindings-20261011`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u cpu bindings 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-bindings-20261011/new-compile/11528/assembly.gz`: LLVM ERROR: Could not load library '/workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so': /workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so: cannot open shared object file: No such file or directory
- `u-cpu-bindings-20261011/new-compile/54/assembly.gz`: LLVM ERROR: Could not load library '/workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so': /workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so: cannot open shared object file: No such file or directory
- `u-cpu-bindings-20261011/bindings.so-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/tools/componentizer/static_calls/pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-cpu-bindings-next/tools/bindings.so"], "rc": 0}
- `u-cpu-bindings-20261011/assembly.so-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so"], "rc": 0}
- `u-cpu-bindings-20261011/new-compile/11528/assembly.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/u-cpu-bindings-next/new-11528/idioms.bc", "-o", "/workspaces/repository/.build/u-cpu-bindings-next/new-11528/assembly.bc"], "rc": 1}
- `u-cpu-bindings-20261011/final-compile/54/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/types.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/abi.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/fences.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-integers,ebpfos-btf-object-types,ebpfos-abi-de
- `u-cpu-bindings-20261011/final-compile/54/types.gz`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":3,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-cpu-bindings-20261011/final-compile/54/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/sections.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/u-cpu-bindings-next/selected/54.bc", "-o", "/workspaces/repository/.build/u-cpu-bindings-next/final-54/idioms.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 37 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-cpu-bindings-20261011.001.csv](u-cpu-bindings-20261011.001.csv).
