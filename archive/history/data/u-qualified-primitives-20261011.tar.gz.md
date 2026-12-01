# u-qualified-primitives-20261011.tar.gz

Recorded 2026-10-10 from `results/u-qualified-primitives-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/qualified-primitives-20261011.md](../../archive/experiments/u-imports/qualified-primitives-20261011.md):

> Raw: `results/u-qualified-primitives-20261011/`, compressed and retained. Verdicts, identities, differential, attempts, WK/source observations. No whole-image compiler/admission run. Four-vCPU KVM, existing GCC candidate configuration and unchanged budgets; original Linux runs separately as oracle.

Recorded command/input/tool observations:

- `u-qualified-primitives-20261011/build-commands.txt.gz`: make -C kernel O=$PWD/.build/u-percpu-symbols/kernel -j8 bzImage
- `u-qualified-primitives-20261011/build-commands.txt.gz`: clang++-18 -O2 -std=c++17 -static -I kernel/tools/lib -I kernel/tools/include -I kernel/tools/include/uapi tests/typed-kernel-memory/qualified_primitives.cpp .build/u-gs-field-updates/libbpf/libbpf.a -lelf -lz -lzstd -o .build/u-qualified-primitives/control

Observed results (source statements, including failed attempts):

- `u-qualified-primitives-20261011/before-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#25)
- `u-qualified-primitives-20261011/checkpatch.log.gz`: Your patch has no obvious style problems and is ready for submission.
- `u-qualified-primitives-20261011/fixed-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#26)
- `u-qualified-primitives-20261011/product-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#27)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 53 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-qualified-primitives-20261011.tar.gz.001.csv](u-qualified-primitives-20261011.tar.gz.001.csv).
