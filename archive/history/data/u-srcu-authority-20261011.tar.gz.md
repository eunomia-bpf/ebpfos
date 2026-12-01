# u-srcu-authority-20261011.tar.gz

Recorded 2026-10-10 from `results/u-srcu-authority-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/srcu-authority-20261011.md](../../archive/experiments/u-imports/srcu-authority-20261011.md):

> Raw **`results/u-srcu-authority-20261011/`** is compressed and retained;
> runner selects only the touched canonical body.
> The initializer census uses the same recovered storage. Incompatible field
> names/pointees, external roots and missing debug descriptions grant nothing;
> NULL initializers remain nullable. Initial host assertion counted an unrelated
> global too; filtering the intended owner fixes that assertion. Annotations **+0**
> (total **1**), read promotions **0**. No kernel change or whole-image run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-srcu-authority-20261011/host/host-fields/renamed-field-writes.tsv.gz`: outcomes[0].status=unresolved
- `u-srcu-authority-20261011/host/host-fields/renamed-field-writes.tsv.gz`: outcomes[1].status=unresolved
- `u-srcu-authority-20261011/host/host-fields/plain-geps-sites.tsv.gz`: outcomes[0].status=field
- `u-srcu-authority-20261011/before-sites.tsv.gz`: outcomes[1].status=unresolved
- `u-srcu-authority-20261011/after-sites.tsv.gz`: outcomes[0].status=field
- `u-srcu-authority-20261011/after-sites.tsv.gz`: outcomes[1].status=field

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 342 regular files and read 235 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-srcu-authority-20261011/host/host-fields/renamed-field-nullability.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-srcu-authority-20261011/host/host-fields/erased-pointee-nullability.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-srcu-authority-20261011/host/host-fields/missing-debug-nullability.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-srcu-authority-20261011/host/host-fields/missing-var-nullability.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-srcu-authority-20261011/host/host-fields/external-root-nullability.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-srcu-authority-20261011/host/host-pointers/poison-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-srcu-authority-20261011/host/host-pointers/nonnull-load-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-srcu-authority-20261011/host/host-pointers/nonnull-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

25 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-srcu-authority-20261011.tar.gz.001.csv](u-srcu-authority-20261011.tar.gz.001.csv).
