# p-frontier-20261006.tar.gz

Recorded 2026-10-10 from `results/p-frontier-20261006.tar.gz`. Run date 2026-10-06 (name); lane P; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/SNAPSHOT-HEADERS.md](../../../experiments/p-planner/SNAPSHOT-HEADERS.md):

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
- `p-frontier-20261006/summary.json`: reported_gain.admitted=0
- `p-frontier-20261006/unified-native-differential.log`: STOS_NATIVE_PASS comparisons=90009 widths=8/16/32/64 zero/tails/unaligned/guards/returns/SP/EAX/pinned/identity
- `p-frontier-20261006/unified-native-differential.log`: STOS_PASS exclusions=9 SP_exclusions=2 LLVM_verified=1 BPF_codegen=7

The extract contains 980 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 41 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-frontier-20261006/cold-probe-input.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-frontier-20261006/cold-probe-output.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-frontier-20261006/source-asm.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-frontier-20261006.tar.gz.001.csv](p-frontier-20261006.tar.gz.001.csv).
