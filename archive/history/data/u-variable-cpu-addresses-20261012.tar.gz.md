# u-variable-cpu-addresses-20261012.tar.gz

Recorded 2026-10-10 from `results/u-variable-cpu-addresses-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/variable-cpu-addresses-20261012.md](../../archive/experiments/u-imports/variable-cpu-addresses-20261012.md):

> Raw `results/u-variable-cpu-addresses-20261012/` retains compressed compiler
> logs, zone/ring and negative verifier logs, both differential outputs and
> `source-and-products.tar.gz`. Initial family preparation lost the reader's
> debug record when replacing its body; libbpf refused missing function info
> before verification or execution. Restoring that record fixes preparation;
> the initial source/products and guest output remain separate. An initial
> zone result assertion expected whitespace in compact JSON; the actual
> rejection was retained and the extraction corrected.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-variable-cpu-addresses-20261012/initial-btf-info-failure.log.gz`: The first generated reader lost its DISubprogram when Function::deleteBody was called; libbpf rejected relocation for missing .BTF.ext function info before verifier admission or execution. Restore that function record and instruction locations before recompiling. Initial source/products and guest output are retained separately.
- `u-variable-cpu-addresses-20261012/initial-load-extract.log.gz`: KVM zone load rejected as recorded. The following assertion expected JSON whitespace absent in the actual compact output; corrected to json.loads and the actual first nullable formal diagnostic.
- `u-variable-cpu-addresses-20261012/build-types.so.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/lib", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/.build/u-variable-cpu-addresses/snapshot/tools/componentizer/btf_type_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-var
- `u-variable-cpu-addresses-20261012/build-assembly.so.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/lib", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/.build/u-variable-cpu-addresses/snapshot/tools/componentizer/plan/x86_ir_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-
- `u-variable-cpu-addresses-20261012/old-host.log.gz`: AssertionError: ('dynamic', 'ptr noundef %0, i64 noundef %1, i64 noundef %2) local_unnamed_addr #0 !dbg !178 {\n  tail call void @llvm.dbg.value(metadata ptr %0, metadata !182, metadata !DIExpression()), !dbg !185\n  tail call void @llvm.dbg.value(metadata i64 %1, metadata !183, metadata !DIExpression()), !dbg !185\n  tail call void @llvm.dbg.value(metadata i64 %2, metadata !184, metadata !DIExpression()), !dbg !185\n  %4 = getelementptr inbounds i64, ptr %0, i64 %1, !dbg !186\n  tail call void asm sideeffect "movq $1,%gs:$0", "=*m,r,~{dirflag},~{fpsr},~{flags}"(ptr elementtype(i64) %4, i64 %2) #2, !dbg !187, !srcloc !188, !ebpfos.a
- `u-variable-cpu-addresses-20261012/initial-differential/bpf/execute.log.gz`: libbpf: prog '__v_scalar_driver': failed to relocate calls: -ENOENT

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 144 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-variable-cpu-addresses-20261012.tar.gz.001.csv](u-variable-cpu-addresses-20261012.tar.gz.001.csv).
