# pp-owner-discovery-20261016-07

Recorded 2026-10-10 from `results/pp-owner-discovery-20261016-07`. Run date 2026-10-16 (name); lane PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/llvm-json-object-ownership.md](../../../docs/dev/lessons/llvm-json-object-ownership.md):

> The factory-source discovery/CSVs
> repeats the borrowed-name defect when its analysis-only LLVM module is destroyed
> before the final projection report is written. The allocator name becomes
> corrupted text, while generated projection bytes remain correct. Copy every
> accumulated name with `.str()` while its module is alive. The malformed report
> and producer remain at `results/pp-owner-discovery-20261016-07/`; the corrected
> real-source report and host controls retain the exact allocator name. This
> repairs reporting and does not change the policy's machine code.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-owner-discovery-20261016-07.001.csv](pp-owner-discovery-20261016-07.001.csv).
