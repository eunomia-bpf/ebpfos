# u-cpu-link-repair-20261012.tar.gz

Recorded 2026-10-10 from `results/u-cpu-link-repair-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/cpu-link-preparation-20261012.md](../../archive/experiments/u-imports/cpu-link-preparation-20261012.md):

> Raw **`results/u-cpu-link-repair-20261012/`**, CSV:
> paired compiler logs, complete verifier output, separate native/BPF execution,
> frozen compiler sources, selected source and recipes are compressed. Initial
> diagnostics are retained: an output-storage test was given an already repaired
> baseline, the scalar-only adapter refused GS assembly, and `--inspect` produced
> no bitcode. Corrected checks complete; none of those preparation mistakes is
> a verifier result. WK alone measures whole-image acceptance.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 78 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-cpu-link-repair-20261012.tar.gz.001.csv](u-cpu-link-repair-20261012.tar.gz.001.csv).
