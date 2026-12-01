# u-load-authority-20261011.tar.gz

Recorded 2026-10-10 from `results/u-load-authority-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/load-authority-20261011.md](../../archive/experiments/u-imports/load-authority-20261011.md):

> Raw: `results/u-load-authority-20261011/` (host controls, three focused matrix
> replays and one clean-L1 loader guest). Canonical IR/BTF/images were referenced
> in place; no full-image compile/load batch ran here. New WK L1 source builds
> generate the table automatically; stock and older frozen compiler interfaces
> stay recorded. An explicit `--field-authority` table is also supported.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-load-authority-20261011/final-report.json`: cases[3].verdict=rejected
- `u-load-authority-20261011/final-report.json`: cases[5].verdict=rejected
- `u-load-authority-20261011/array-controls/fields-writes.tsv`: outcomes[0].status=field
- `u-load-authority-20261011/array-controls/fields-writes.tsv`: outcomes[1].status=field
- `u-load-authority-20261011/array-controls/fields-writes.tsv`: outcomes[2].status=field
- `u-load-authority-20261011/wk-host-controls.log`: ..............KVM batch complete; admitted 1
- `u-load-authority-20261011/wk-host-controls.log`: KVM batch complete; admitted 2
- `u-load-authority-20261011/wk-host-controls.log`: ...sequential single-pass benchmark: loop-counts.so; baseline /tmp/tmp1660lnq8/results/baseline

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 514 regular files and read 370 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-load-authority-20261011/kvm-array.log: text exceeded the reader limit; its size is recorded in the CSV
- u-load-authority-20261011/kvm-final.log: text exceeded the reader limit; its size is recorded in the CSV
- u-load-authority-20261011/kvm.log: text exceeded the reader limit; its size is recorded in the CSV
- u-load-authority-20261011/pointer-controls/asm-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-load-authority-20261011/pointer-controls/bulk-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-load-authority-20261011/pointer-controls/external-initializer-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-load-authority-20261011/pointer-controls/initializer-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-load-authority-20261011/pointer-controls/nonnull-call-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review

23 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-load-authority-20261011.tar.gz.001.csv](u-load-authority-20261011.tar.gz.001.csv), [u-load-authority-20261011.tar.gz.002.csv](u-load-authority-20261011.tar.gz.002.csv), [u-load-authority-20261011.tar.gz.003.csv](u-load-authority-20261011.tar.gz.003.csv).
