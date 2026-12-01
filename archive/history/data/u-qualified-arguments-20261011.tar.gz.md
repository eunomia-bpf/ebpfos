# u-qualified-arguments-20261011.tar.gz

Recorded 2026-10-10 from `results/u-qualified-arguments-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/qualified-arguments-20261011.md](../../archive/experiments/u-imports/qualified-arguments-20261011.md):

> Raw **`results/u-qualified-arguments-20261011/`**, compressed and retained.
> Every case/message,
> identities,
> differential counts.
> All safety controls load only; **no unsafe program executes**. Actual program BTF
> loads and globals are independently checked. Canonical inputs stay in place.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-qualified-arguments-20261011/lifetime-kernel-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#29)
- `u-qualified-arguments-20261011/kernel-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#28)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 146 regular files and read 57 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-qualified-arguments-20261011.tar.gz.001.csv](u-qualified-arguments-20261011.tar.gz.001.csv).
