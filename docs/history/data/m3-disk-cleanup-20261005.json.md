# m3-disk-cleanup-20261005.json

Recorded 2026-10-10 from `results/m3-disk-cleanup-20261005.json`. Run date 2026-10-05 (name); lane M3; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md):

> Before rebuilding, M3 removed 438,252 KiB (428 MiB) of obsolete build
> outputs, including completed migration guest images and earlier diagnostic
> variants. Only `.build/m3-cpp-port` and `.build/m3-discovery-inputs` remain
> for the active census. The remaining completed M3 result directory was
> compressed to `.tar.gz`; recorded migration evidence remains available.
> Cleanup details: `results/m3-disk-cleanup-20261005.json`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m3-disk-cleanup-20261005.json.001.csv](m3-disk-cleanup-20261005.json.001.csv).
