# sc-apic-authority-20261012T113508Z.tar.gz

Recorded 2026-10-10 from `results/sc-apic-authority-20261012T113508Z.tar.gz`. Run date 2026-10-12T11:35:08Z (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/APIC-WRITER-AUTHORITY-20261012.md](../../archive/experiments/sc-static-calls/APIC-WRITER-AUTHORITY-20261012.md):

> Key CSV. Raw scoped queries, controls,
> headers, failed attempts and receipts:
> `results/sc-apic-authority-20261012T113508Z/`, compressed as
> `results/sc-apic-authority-20261012T113508Z.tar.gz`. Prepared CAS
> `e0dedb45823c688d70b0da95e01700b232f7f77dee2716e1743246d3156ac3ff`
> was leased and decoded in memory; no canonical asset copy/full batch/KVM.
> WK retired the original table during the query; its exact cached recipe and
> content hash recover it. The first control run also exposed a stale erased-
> pointer diagnostic expectation; correcting that label leaves its refusal
> unchanged. The interrupted broad global-root query supplies no result.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-apic-authority-20261012T113508Z/build-missing-header.log`: /workspaces/repository/tools/componentizer/idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `sc-apic-authority-20261012T113508Z/build-reader-api.log`: results/sc-apic-authority-20261012T113508Z/query.cpp:10:15: error: no matching function for call to 'getLazyBitcodeModule'
- `sc-apic-authority-20261012T113508Z/authority-before.tsv`: outcomes[0].reason=0 native VARs
- `sc-apic-authority-20261012T113508Z/authority-before.tsv`: outcomes[1].reason=0 native VARs
- `sc-apic-authority-20261012T113508Z/authority-before.tsv`: outcomes[2].reason=0 native VARs
- `sc-apic-authority-20261012T113508Z/source.tsv`: outcomes[55].reason=
- `sc-apic-authority-20261012T113508Z/source.tsv`: outcomes[56].reason=
- `sc-apic-authority-20261012T113508Z/source.tsv`: outcomes[57].reason=

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 290 regular files and read 195 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-apic-authority-20261012T113508Z/controls-after/erased-pointee-nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-apic-authority-20261012T113508Z/controls-after/external-root-nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-apic-authority-20261012T113508Z/controls-after/missing-debug-nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-apic-authority-20261012T113508Z/controls-after/missing-var-nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-apic-authority-20261012T113508Z/controls-after/renamed-field-nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-apic-authority-20261012T113508Z/controls-before-corrected/erased-pointee-nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-apic-authority-20261012T113508Z/controls-before-corrected/external-root-nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-apic-authority-20261012T113508Z/controls-before-corrected/missing-debug-nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sc-apic-authority-20261012T113508Z.tar.gz.001.csv](sc-apic-authority-20261012T113508Z.tar.gz.001.csv), [sc-apic-authority-20261012T113508Z.tar.gz.002.csv](sc-apic-authority-20261012T113508Z.tar.gz.002.csv).
