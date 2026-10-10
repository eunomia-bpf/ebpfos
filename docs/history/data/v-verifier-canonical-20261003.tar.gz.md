# v-verifier-canonical-20261003.tar.gz

Recorded 2026-10-10 from `results/v-verifier-canonical-20261003.tar.gz`. Run date 2026-10-03 (name); lane V; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Input: the older 993-function selection in
> `results/m2-root-layout-20261003/merged/coverage.tsv` and the raw guest logs
> named by each coverage row. `audit.py` extracts the named first missing BTF
> symbol or the terminal stock-verifier diagnostic for each of the three
> assigned rejection classes. Raw per-function rows and grouped counts are in
> `results/v-verifier-canonical-20261003/`.
> The guest reports Linux 7.1.8; the matching image SHA-256 is
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> The compiler reports Ubuntu Clang/LLVM 18.1.3.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-verifier-canonical-20261003/failures.tsv`: rows=140
- `v-verifier-canonical-20261003/counts.tsv`: rows=59
- `v-verifier-canonical-20261003.tar.gz:artifact-counts`: regular_files=2
- `v-verifier-canonical-20261003.tar.gz:artifact-counts`: member_bytes=15511

The extract contains 962 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-verifier-canonical-20261003/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-verifier-canonical-20261003.tar.gz.001.csv](v-verifier-canonical-20261003.tar.gz.001.csv).
