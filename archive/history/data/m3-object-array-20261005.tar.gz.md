# m3-object-array-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-object-array-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 5,935,104 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> The canonical rerun in `results/m3-object-array-20261005/` adds 2,853 exact
> access records net (1,025 removed, 3,878 added), retaining 119,738 unchanged.
> Candidates move 1,264 to 1,289 (827 single-source, 453 shared, nine table-only);
> typed imports move 15,033 to 16,201. BusyBox assignments move 581 to 584/1,031,
> and multiple assignments 246 to 254. All assignments and per-component
> function counts are generated; median three members, maximum 984.
> Four table owners become tied and remain unassigned; six table assignments
> change. Assigned tables move 1,005 to 1,001, of which 999 are BTF-typed.
> Nominal excluded offsets fall 335 to 91. All BTF hashes remain unchanged.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-object-array-20261005/test-before.log`: AssertionError: {'second': '@bit288', 'previous': '@bit18446744073709551520', 'object_address': '@bit256'}
- `m3-object-array-20261005/manifest.json.gz`: callback_registrations[1].status=btf_type_mismatch
- `m3-object-array-20261005/field-delta.json`: added[0].status=single_source_candidate
- `m3-object-array-20261005/field-delta.json`: added[0].reason=exact_writers_single_source
- `m3-object-array-20261005/field-delta.json`: added[1].status=single_source_candidate
- `m3-object-array-20261005/table-delta.json`: newly_unassigned.set_root.unassigned.reason=tied_writer_overlap
- `m3-object-array-20261005.tar.gz:artifact-counts`: regular_files=30
- `m3-object-array-20261005.tar.gz:artifact-counts`: member_bytes=24766277

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 30 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- m3-object-array-20261005/declarations-after.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-object-array-20261005/declarations-before.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-object-array-20261005.tar.gz.001.csv](m3-object-array-20261005.tar.gz.001.csv), [m3-object-array-20261005.tar.gz.002.csv](m3-object-array-20261005.tar.gz.002.csv), [m3-object-array-20261005.tar.gz.003.csv](m3-object-array-20261005.tar.gz.003.csv), [m3-object-array-20261005.tar.gz.004.csv](m3-object-array-20261005.tar.gz.004.csv), [m3-object-array-20261005.tar.gz.005.csv](m3-object-array-20261005.tar.gz.005.csv), [m3-object-array-20261005.tar.gz.006.csv](m3-object-array-20261005.tar.gz.006.csv), [m3-object-array-20261005.tar.gz.007.csv](m3-object-array-20261005.tar.gz.007.csv), [m3-object-array-20261005.tar.gz.008.csv](m3-object-array-20261005.tar.gz.008.csv), [m3-object-array-20261005.tar.gz.009.csv](m3-object-array-20261005.tar.gz.009.csv), [m3-object-array-20261005.tar.gz.010.csv](m3-object-array-20261005.tar.gz.010.csv), [m3-object-array-20261005.tar.gz.011.csv](m3-object-array-20261005.tar.gz.011.csv), [m3-object-array-20261005.tar.gz.012.csv](m3-object-array-20261005.tar.gz.012.csv), [m3-object-array-20261005.tar.gz.013.csv](m3-object-array-20261005.tar.gz.013.csv), [m3-object-array-20261005.tar.gz.014.csv](m3-object-array-20261005.tar.gz.014.csv), [m3-object-array-20261005.tar.gz.015.csv](m3-object-array-20261005.tar.gz.015.csv), [m3-object-array-20261005.tar.gz.016.csv](m3-object-array-20261005.tar.gz.016.csv), [m3-object-array-20261005.tar.gz.017.csv](m3-object-array-20261005.tar.gz.017.csv), [m3-object-array-20261005.tar.gz.018.csv](m3-object-array-20261005.tar.gz.018.csv), [m3-object-array-20261005.tar.gz.019.csv](m3-object-array-20261005.tar.gz.019.csv), [m3-object-array-20261005.tar.gz.020.csv](m3-object-array-20261005.tar.gz.020.csv), [m3-object-array-20261005.tar.gz.021.csv](m3-object-array-20261005.tar.gz.021.csv), [m3-object-array-20261005.tar.gz.022.csv](m3-object-array-20261005.tar.gz.022.csv), [m3-object-array-20261005.tar.gz.023.csv](m3-object-array-20261005.tar.gz.023.csv), [m3-object-array-20261005.tar.gz.024.csv](m3-object-array-20261005.tar.gz.024.csv).
