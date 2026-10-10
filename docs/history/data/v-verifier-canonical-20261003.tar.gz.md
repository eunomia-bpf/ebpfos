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

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- v-verifier-canonical-20261003/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-verifier-canonical-20261003.tar.gz.001.csv](v-verifier-canonical-20261003.tar.gz.001.csv).
