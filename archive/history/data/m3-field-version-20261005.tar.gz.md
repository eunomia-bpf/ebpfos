# m3-field-version-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-field-version-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 94,208 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md):

> Latest whole-IR census remains **1,605 components**, **584/1,031 BusyBox
> assignments**, **17,083 typed imports** plus **213 unresolved**, and **9,708
> ownership rows**. All count deltas are zero; no new compiler admission or
> composed running gain is claimed. Raw regression, before/after builds and
> identical-input comparison: `results/m3-field-version-20261005/`.
> Latest four-vCPU migration remains `results/m3-tag-contract-20261005/kvm/`:
> 16 live buffers and normal/fault rollback. Arena compatibility provides
> isolation, not verification of the migrated graph.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-field-version-20261005/before-tests.log`: AssertionError: stale type version produced field-write declarations
- `m3-field-version-20261005/field-load/14152.tsv`: rows=1
- `m3-field-version-20261005/field-load/14152.tsv`: numeric.offset_bytes.count=1
- `m3-field-version-20261005/field-load/14152.tsv`: numeric.size_bytes.count=1
- `m3-field-version-20261005/fields.tsv`: rows=395
- `m3-field-version-20261005.tar.gz:artifact-counts`: regular_files=340
- `m3-field-version-20261005.tar.gz:artifact-counts`: member_bytes=428256

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 340 regular files and read 338 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- m3-field-version-20261005/selected-field-load/14152.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-field-version-20261005/selected-field-load/13070.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-field-version-20261005/selected-field-load/12247.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-field-version-20261005/selected-field-load/12595.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-field-version-20261005/selected-field-load/3227.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-field-version-20261005/selected-field-load/13499.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-field-version-20261005/selected-field-load/13061.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-field-version-20261005/selected-field-load/3442.tsv: no unambiguous named header; cells retained by position, column meanings need review

160 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-field-version-20261005.tar.gz.001.csv](m3-field-version-20261005.tar.gz.001.csv), [m3-field-version-20261005.tar.gz.002.csv](m3-field-version-20261005.tar.gz.002.csv).
