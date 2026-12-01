# u-cpu-witnesses-20261012.tar.gz

Recorded 2026-10-10 from `results/u-cpu-witnesses-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/cpu-initializer-witnesses-20261012.md](../../archive/experiments/u-imports/cpu-initializer-witnesses-20261012.md):

> Raw **`results/u-cpu-witnesses-20261012/`**, CSV:
> compressed paired outputs, complete logs, frozen sources/products and separate
> native/BPF execution. LLVM 18.1.3; matching fixture-free L1 `35c68d729`, image
> `1d1d9af62b94`; limits unchanged. Initial counterexamples are retained: the
> two-function recipe lacked the real initializer callback; linkage alone left
> orphan BTF extern variables; debug deferral initially hid initializer facts
> from a reader. The final form preserves those facts and emits no orphan
> variables. Initial host namespace/declaration mistakes are retained separately.
> No kernel change or whole-image batch. Annotations **+0 / 1 total**.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-witnesses-20261012/available-only/host-build.log.gz`: /workspaces/repository/tools/componentizer/idioms/test_source_initializer_witnesses.cpp:30:5: error: use of undeclared identifier 'retainCpuInitializer'; did you mean 'ebpfos::retainCpuInitializer'?
- `u-cpu-witnesses-20261012/available-only/host-build.log.gz`: /workspaces/repository/tools/componentizer/idioms/test_source_initializer_witnesses.cpp:33:5: error: use of undeclared identifier 'preserveInitializerWitnesses'; did you mean 'ebpfos::preserveInitializerWitnesses'?
- `u-cpu-witnesses-20261012/available-only/host-build.log.gz`: /workspaces/repository/tools/componentizer/idioms/test_source_initializer_witnesses.cpp:42:12: error: use of undeclared identifier 'preserveInitializerWitnesses'; did you mean 'ebpfos::preserveInitializerWitnesses'?
- `u-cpu-witnesses-20261012/host-declaration-getter.log.gz`: host: /usr/lib/llvm-18/include/llvm/IR/GlobalVariable.h:146: Constant *llvm::GlobalVariable::getInitializer(): Assertion `hasInitializer() && "GV doesn't have initializer!"' failed.
- `u-cpu-witnesses-20261012/build-types.so.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/.build/u-cpu-witnesses/snapshot/tools/componentizer/btf_type_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-cpu-witnesses/products/types.so"], "rc": 0}
- `u-cpu-witnesses-20261012/build-assembly.so.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/.build/u-cpu-witnesses/snapshot/tools/componentizer/plan/x86_ir_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-cpu-witnesses/products/assembly.so"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 163 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-cpu-witnesses-20261012.tar.gz.001.csv](u-cpu-witnesses-20261012.tar.gz.001.csv).
