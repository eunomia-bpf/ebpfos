# m3-census-current-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-census-current-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md):

> The first run used pin `20261005-c58c6a6dc`: 1,608 components, 583/1,016
> BusyBox assignments and 9,734 field rows. Its raw output remains in
> `results/m3-census-current-20261005/`. The pin changed during the final audit,
> so the runner was rerun on the 990-function pin. Component, import and field
> counts are unchanged between those two runs; 17 fewer measured functions are
> assigned. `census.json` records this second-run numeric comparison.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-census-current-20261005/canonical.json`: count=1016
- `m3-census-current-20261005/field-summary.json`: ambiguous_reasons.ambiguous_source_type=291
- `m3-census-current-20261005/field-summary.json`: ambiguous_reasons.multiple_writer_sources=1872
- `m3-census-current-20261005/summary.json`: count_delta.unassigned_ops_tables=3
- `m3-census-current-20261005.tar.gz:artifact-counts`: regular_files=13
- `m3-census-current-20261005.tar.gz:artifact-counts`: member_bytes=62227

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 13 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- m3-census-current-20261005/discovery.log: oversized single log line bytes of text not read

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-census-current-20261005.tar.gz.001.csv](m3-census-current-20261005.tar.gz.001.csv).
