# u-qualified-loads-20261011.tar.gz

Recorded 2026-10-10 from `results/u-qualified-loads-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/qualified-loads-20261011.md](../../archive/experiments/u-imports/qualified-loads-20261011.md):

> Load runner,
> differential runner,
> effect extract,
> all phase/execution identities.
> The differential reuses earlier pipeline-produced canonical objects; it checks
> valid ordinary-memory effects, not qualified-pointer writes or fault fidelity.
> The added upstream selftests are **not run by their harness**; equivalent
> symbol/global-call cases are actually checked in KVM. Source/configuration,
> fixture and product diffs, build logs, ELF/binaries and compressed guest outputs
> are retained in `results/u-qualified-loads-20261011/`. Every load phase is identified in the adjacent CSV. No canonical IR/BTF/image was copied. Annotations +0,
> total 1; phase/ownership and core dynamic-per-CPU producers remain open.

Recorded command/input/tool observations:

- `u-qualified-loads-20261011/build-command.txt.gz`: make -C kernel O=/workspaces/repository/.build/u-percpu-symbols/kernel -j8 VMLINUX_PERCPU_LAYOUT=1 bzImage
- `u-qualified-loads-20261011/build-command.txt.gz`: base=ef71729749fd4c67a415bb4ba023e4de1187bfba
- `u-qualified-loads-20261011/build-command.txt.gz`: product=9ecbe412c

Observed results (source statements, including failed attempts):

- `u-qualified-loads-20261011/complete-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#23)
- `u-qualified-loads-20261011/checkpatch.log.gz`: .build/u-qualified-loads/verifier.patch has no obvious style problems and is ready for submission.
- `u-qualified-loads-20261011/baseline-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#20)
- `u-qualified-loads-20261011/final-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#22)
- `u-qualified-loads-20261011/fixed-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#21)
- `u-qualified-loads-20261011/product-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#24)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 69 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-qualified-loads-20261011.tar.gz.001.csv](u-qualified-loads-20261011.tar.gz.001.csv).
