# rt-protection-layout-probe-20261014-01

Recorded 2026-10-10 from `results/rt-protection-layout-probe-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/protection-layout-analysis.md](../../archive/experiments/rt-component-runtime/protection-layout-analysis.md):

> Host probe `results/rt-protection-layout-probe-20261014-01/` found a separate
> reporting bug: `retained_work_members` matched basenames anywhere in a work
> archive. For the signal run, `work/prior-vma/generated.c` (671,107 bytes) silently
> replaced `work/generated.c` (1,338,665 bytes). The root schema survived a later
> archive position, producing a false comparison of two different components.
> Both initial and corrected comparison reports remain compressed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-protection-layout-probe-20261014-01.001.csv](rt-protection-layout-probe-20261014-01.001.csv).
