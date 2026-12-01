# u-system-index-regression-20261012.tar.gz

Recorded 2026-10-10 from `results/u-system-index-regression-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/indexed-cpu-arithmetic-20261012.md](../../archive/experiments/u-imports/indexed-cpu-arithmetic-20261012.md):

> Raw: `results/u-system-index-regression-20261012/`, compressed. Only one
> canonical function is extracted; two small instruction-family sources are
> compiled separately. Canonical IR/BTF/images stay in place. Tool sources are
> frozen from `57a4d8cc7514`, plus these two headers; the comparison changes the
> binding pass while sharing the other compiler products. All four CPU-header
> consumers build. **54 source forms and 558 compatibility assertions** pass.
> `source-and-products.tar.gz` retains small selected inputs, host controls,
> orchestration, emitted objects and field tables. Logs retain exact commands
> and return codes. A final type-check ordering correction produces
> **byte-identical** core, positive and negative objects; the actual KVM objects
> remain the tested final compiler outputs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-system-index-regression-20261012/core-core.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-system-index-regression-20261012/core-core.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-system-index-regression-20261012/assembly-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", "/workspaces/repository/.build/u-system-index-regression/snapshot/tools/componentizer/plan/x86_ir_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/.build/u-system-index-regression/products/assembly.so"], "
- `u-system-index-regression-20261012/core-prepare.log.gz`: IMPLICIT_INTEGER_RESULT_ABI functions=0
- `u-system-index-regression-20261012/core-prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-system-index-regression-20261012/core-prepare.log.gz`: FINITE_SYMBOL_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 151 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-system-index-regression-20261012.tar.gz.001.csv](u-system-index-regression-20261012.tar.gz.001.csv).
