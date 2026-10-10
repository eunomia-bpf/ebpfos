# v-current-u-feature-audit-20261003.tar.gz

Recorded 2026-10-10 from `results/v-current-u-feature-audit-20261003.tar.gz`. Run date 2026-10-03 (name); lane V; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The newer `m2-canonical-u-feature-20261003` matching-image KVM round has
> 999 selected functions, **260 BPF objects**, and **101 stock-verifier
> admissions**. Its first-failure classes include 75 missing BTF externs,
> 35 pointer-type failures, and 30 invalid accesses. The raw audit is
> `results/v-current-u-feature-audit-20261003/`; `audit.py` now stops at the
> next case marker when a guest log has a complete verifier report but loses
> its end marker (observed for `__d_lookup_unhash`).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- v-current-u-feature-audit-20261003/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-current-u-feature-audit-20261003.tar.gz.001.csv](v-current-u-feature-audit-20261003.tar.gz.001.csv).
