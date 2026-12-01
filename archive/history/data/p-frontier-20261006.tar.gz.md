# p-frontier-20261006.tar.gz

Recorded 2026-10-10 from `results/p-frontier-20261006.tar.gz`. Run date 2026-10-06 (name); workstream P; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/p-planner/SNAPSHOT-HEADERS.md](../../archive/experiments/p-planner/SNAPSHOT-HEADERS.md):

> The full unified preparation and its logs are recorded under
> `results/p-frontier-20261006.tar.gz`. This is compiler-build evidence, not a
> new execution claim. Latest P matching real-KVM result remains **791 compiled /
> 22 admitted /21 composed running**, from
> `results/p-string-stores-20261006.tar.gz`; this preparation repair claims
> **+0 compiled /+0 admitted /+0 running** beyond that measured result.
> No kernel, verifier, authority or bytecode changes.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-frontier-20261006/before-layout-prepare-driver.log`: subprocess.CalledProcessError: Command '['nice', '-n', '10', 'clang++', '-O2', '-shared', '-fPIC', PosixPath('/workspaces/repository/.build/p-x86-active/cold-unified/subprograms.cpp'), '-o', PosixPath('/workspaces/repository/.build/p-x86-active/cold-unified/subprograms.so'), '-I/usr/lib/llvm-18/include', '-std=c++17', '-fno-exceptions', '-funwind-tables', '-D_GNU_SOURCE', '-D__STDC_CONSTANT_MACROS', '-D__STDC_FORMAT_MACROS', '-D__STDC_LIMIT_MACROS', '-L/usr/lib/llvm-18/lib', '-lLLVM-18', '-Wl,-z,defs']' returned non-zero exit status 1.
- `p-frontier-20261006/before-layout-subprograms-build.log`: /workspaces/repository/.build/p-x86-active/cold-unified/subprograms.h:9:10: fatal error: '../debug_linkage.h' file not found
- `p-frontier-20261006/before-layout-subprograms-build.log`: 1 error generated.
- `p-frontier-20261006/unified-native-differential.log`: STOS_PASS exclusions=9 SP_exclusions=2 LLVM_verified=1 BPF_codegen=7
- `p-frontier-20261006.tar.gz:artifact-counts`: regular_files=41
- `p-frontier-20261006.tar.gz:artifact-counts`: member_bytes=79073

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 41 regular files and read 42 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-frontier-20261006/cold-probe-input.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-frontier-20261006/cold-probe-output.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-frontier-20261006/source-asm.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-frontier-20261006.tar.gz.001.csv](p-frontier-20261006.tar.gz.001.csv).
