# pp-projection-host-20261016-03

Recorded 2026-10-10 from `results/pp-projection-host-20261016-03`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/projection-analysis.md](../../archive/experiments/pp-process-versions/projection-analysis.md):

> Host outputs are retained separately at `results/pp-projection-host-20261016-02/`
> (initial ten checks) and `results/pp-projection-host-20261016-03/` (final eleven).
> Initial image `results/pp-projection-image-20261016-01/` builds but is not executed.
> Corrected image `results/pp-projection-image-20261016-02/` refreshes the owner's
> BTF and regenerates the Linux initcall selectors. It is the only image used by
> this step's KVM run. Commands, source bitcode, compilers, configured headers,
> owner BTF and images remain archived. Attempts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 45 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-projection-host-20261016-03.001.csv](pp-projection-host-20261016-03.001.csv).
