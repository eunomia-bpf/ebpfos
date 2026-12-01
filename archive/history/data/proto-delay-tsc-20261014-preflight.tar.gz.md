# proto-delay-tsc-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-delay-tsc-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/delay-tsc-verified-steps/README.md](../../../experiments/proto/archive/loops/delay-tsc-verified-steps/README.md):

> Compressed raw: `results/proto-delay-tsc-20261014-preflight/`, `results/proto-delay-tsc-20261014-01/` and `results/proto-delay-tsc-20261014-02/`; analysis, attempts.csv, context.csv. The first controller link failed on five observation-label definitions instead of extern declarations, before any KVM run. Its executable sections match the repaired attempt; BPF debug build paths differ. The second attempt's guests pass. Two report-only assertions were corrected: anonymous SSA numbering changed after debug removal, and full-object comparison included those debug paths. No compiler or guest rerun followed. Canonical IR/BTF/images stay in place; no whole-image batch runs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-delay-tsc-20261014-preflight.tar.gz.001.csv](proto-delay-tsc-20261014-preflight.tar.gz.001.csv).
