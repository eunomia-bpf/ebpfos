# u-instruction-writers-20261012.tar.gz

Recorded 2026-10-10 from `results/u-instruction-writers-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/instruction-pointer-writers-20261012.md](../../archive/experiments/u-imports/instruction-pointer-writers-20261012.md):

> Raw: `results/u-instruction-writers-20261012/`, compressed guest consoles,
> commands/output archives, verifier logs, source snapshots, selected generated
> IR/objects/tables, host controls, differential records and identities. No
> canonical IR, BTF or image was copied. Only scoped source units were compiled;
> WK retains the sole whole-image run. Actual identities:

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-instruction-writers-20261012/current-types-build-shared.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `u-instruction-writers-20261012/current-types-build.log.gz`: /usr/bin/ld: failed to set dynamic section sizes: bad value
- `u-instruction-writers-20261012/current-types-build-final.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-fPIC", "-shared", "-Wl,-z,defs", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/lib", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/include", "/workspaces/repository/.build/u-instruction-writers/snapshot/tools/componentizer/btf_type_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-instru
- `u-instruction-writers-20261012/current-types-build-shared.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-fPIC", "-shared", "-Wl,-z,defs", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/lib", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/include", "/workspaces/repository/.build/u-instruction-writers/snapshot/tools/componentizer/btf_type_pass.cpp", "-lbpf", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-instruction-wri
- `u-instruction-writers-20261012/current-types-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-fPIC", "-shared", "-Wl,-z,defs", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/lib", "-I", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/include", "/workspaces/repository/.build/u-instruction-writers/snapshot/tools/componentizer/btf_type_pass.cpp", "/workspaces/repository/.build/u-core-cpu/kernel-source/tools/lib/bpf/libbpf.a", "-lelf",
- `u-instruction-writers-20261012/current-types-build.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 862 regular files and read 352 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-instruction-writers-20261012/compat/module-asm-writer-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-instruction-writers-20261012/compat/guarded-after-store-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-instruction-writers-20261012/compat/poison-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-instruction-writers-20261012/compat/nonnull-load-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-instruction-writers-20261012/compat/nonnull-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-instruction-writers-20261012/compat/bulk-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-instruction-writers-20261012/compat/guarded-call-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-instruction-writers-20261012/compat/external-initializer-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

31 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-instruction-writers-20261012.tar.gz.001.csv](u-instruction-writers-20261012.tar.gz.001.csv).
