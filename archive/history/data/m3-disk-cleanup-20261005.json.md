# m3-disk-cleanup-20261005.json

Recorded 2026-10-10 from `results/m3-disk-cleanup-20261005.json`. Run date 2026-10-05 (name); workstream M3; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md):

> Before rebuilding, M3 removed 438,252 KiB (428 MiB) of obsolete build
> outputs, including completed migration guest images and earlier diagnostic
> variants. Only `.build/m3-cpp-port` and `.build/m3-discovery-inputs` remain
> for the active census. The remaining completed M3 result directory was
> compressed to `.tar.gz`; recorded migration evidence remains available.
> Cleanup details: `results/m3-disk-cleanup-20261005.json`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-disk-cleanup-20261005.json:artifact-counts`: regular_files=1
- `m3-disk-cleanup-20261005.json:artifact-counts`: member_bytes=2585

The extract contains 66 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-disk-cleanup-20261005.json.001.csv](m3-disk-cleanup-20261005.json.001.csv).
