# u-indexed-gs-stores-20261012.tar.gz

Recorded 2026-10-10 from `results/u-indexed-gs-stores-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/indexed-gs-stores-20261012.md](../../archive/experiments/u-imports/indexed-gs-stores-20261012.md):

> Raw: `results/u-indexed-gs-stores-20261012/`, including compressed native and
> KVM outputs, initial rejected candidates, final verifier/JIT logs, compiler
> source/products and recipes. The initial candidate headers in the archive
> are reconstructed from the frozen before source and recorded edits; its
> actual compiled products and rejection logs are retained. An initial host
> declaration used a typedef graph that did not match the native field graph;
> using the exact native declaration corrected that diagnostic fixture before
> execution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-indexed-gs-stores-20261012/initial-bpf-immediate.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `u-indexed-gs-stores-20261012/initial-bpf-immediate.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-indexed-gs-stores-20261012/repair-build-types.so.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/lib", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/.build/u-indexed-gs-stores/snapshot/tools/componentizer/btf_type_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-indexed-
- `u-indexed-gs-stores-20261012/initial-bpf-register.log.gz`: libbpf: failed to load object '/register.o'
- `u-indexed-gs-stores-20261012/before-build-assembly.so.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/lib", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/.build/u-indexed-gs-stores/baseline-snapshot/tools/componentizer/plan/x86_ir_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.buil
- `u-indexed-gs-stores-20261012/indexed-before.log.gz`: AssertionError: ('reg8', 'i64 noundef %0, i8 noundef zeroext %1) local_unnamed_addr #0 !dbg !241 {\n  tail call void @llvm.dbg.value(metadata i64 %0, metadata !245, metadata !DIExpression()), !dbg !247\n  tail call void @llvm.dbg.value(metadata i8 %1, metadata !246, metadata !DIExpression()), !dbg !247\n  %3 = getelementptr inbounds i8, ptr getelementptr inbounds (%struct.ebpfos_percpu_store_sample, ptr @ebpfos_percpu_store_sample, i64 0, i32 1), i64 %0, !dbg !248\n  tail call void asm sideeffect "movb $1,%gs:$0", "=*m,r,~{memory},~{dirflag},~{fpsr},~{flags}"(ptr nonnull elementtype(i8) %3, i8 %1) #2, !dbg !249, !srcloc !250, !ebpfo

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 214 regular files and read 60 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-indexed-gs-stores-20261012.tar.gz.001.csv](u-indexed-gs-stores-20261012.tar.gz.001.csv).
