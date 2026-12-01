# u-gs-compare-20261012.tar.gz

Recorded 2026-10-10 from `results/u-gs-compare-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/gs-compare-20261012.md](../../archive/experiments/u-imports/gs-compare-20261012.md):

> Raw: `results/u-gs-compare-20261012/`, including compressed KVM commands,
> serial output, verifier/JIT logs, native traces, source/products archives and
> the recipes. Canonical IR, BTF and images stay in place. No whole-image batch
> was run. WK confirms the previous narrow-XADD step in its
> containing scoped check:
> fixed six-hub delta 0/0/0. Zone's dynamic GS binding already compiles; its
> nullable formal and ring's nullable descriptor arithmetic remain open.
> Indexed pointer stores, CPU object producers, linked/deleted field phases
> and retry termination remain separate compiler obligations.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-gs-compare-20261012/normalized-decoder-before.log.gz`: AssertionError: ('gs8_old', 'ptr noundef %0, i8 noundef zeroext %1, i8 noundef zeroext %2, ptr nocapture noundef readnone %3) local_unnamed_addr #0 !dbg !15 {\n  tail call void @llvm.dbg.value(metadata ptr %0, metadata !33, metadata !DIExpression()), !dbg !37\n  tail call void @llvm.dbg.value(metadata i8 %1, metadata !34, metadata !DIExpression()), !dbg !37\n  tail call void @llvm.dbg.value(metadata i8 %2, metadata !35, metadata !DIExpression()), !dbg !37\n  tail call void @llvm.dbg.value(metadata ptr %3, metadata !36, metadata !DIExpression()), !dbg !37\n  %5 = getelementptr inbounds %struct.sample, ptr %0, i64 0, i32 1, !dbg !38\n
- `u-gs-compare-20261012/private-kernel-build.log.gz`: 500 | sta  t270i | cD E__FaIlNwEa_yLsO_CiKn_lGiUnAeR Dc_l1a(srsw_s#e#m__nwarmei##_t class_##_name##_constructor(_type *l) \
- `u-gs-compare-20261012/product-kernel-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#2)
- `u-gs-compare-20261012/baseline-build-types.so.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/lib", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/.build/u-gs-compare/baseline-snapshot/tools/componentizer/btf_type_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-gs-com
- `u-gs-compare-20261012/private-kernel-build-retry.log.gz`: 272 |   D272E | FDIENFIEN_EL_LOOCCKK__GUGAURIn file included from AD/workspaces/repository/.build/u-gs-compare/kernel-source/arch/x86/boot/compressed/error.cR_D:1_7_1:
- `u-gs-compare-20261012/private-kernel-build-retry.log.gz`: )In file included from _/workspaces/repository/.build/u-gs-compare/kernel-source/arch/x86/boot/compressed/misc.hTIn file included from :34/workspaces/repository/.build/u-gs-compare/kernel-source/arch/x86/boot/compressed/error.c)::
- `u-gs-compare-20261012/private-kernel-build-retry.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#1)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 231 regular files and read 73 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-gs-compare-20261012.tar.gz.001.csv](u-gs-compare-20261012.tar.gz.001.csv).
