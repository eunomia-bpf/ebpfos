# m3-object-array-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-object-array-20261005.tar.gz`. Run date 2026-10-05 (name); lane M3; stored allocation 5,935,104 bytes.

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

- `m3-object-array-20261005/component-delta.json`: changed_components[181].fields.write_type_versions.before.trace_event_raw_percpu_alloc_percpu_fail=c5d7d72d1346d60e41d8b8ef374885b2a04af3429778d77018844b1a56798d70
- `m3-object-array-20261005/component-delta.json`: changed_components[181].fields.write_type_versions.after.trace_event_raw_percpu_alloc_percpu_fail=c5d7d72d1346d60e41d8b8ef374885b2a04af3429778d77018844b1a56798d70
- `m3-object-array-20261005/component-delta.json`: changed_components[8].fields.field_accesses.before.runtime_count.readers[0]=acpi_enable_gpe_cond
- `m3-object-array-20261005/component-delta.json`: changed_components[8].fields.field_accesses.before.runtime_count.readers[1]=acpi_ev_add_gpe_reference
- `m3-object-array-20261005/component-delta.json`: changed_components[8].fields.field_accesses.before.runtime_count.readers[2]=acpi_ev_install_gpe_handler
- `m3-object-array-20261005/table-delta.json`: newly_unassigned.htab_map_ops.unassigned.reason=tied_writer_overlap
- `m3-object-array-20261005/table-delta.json`: newly_unassigned.perf_event_verifier_ops.unassigned.reason=tied_writer_overlap
- `m3-object-array-20261005/table-delta.json`: newly_unassigned.set_root.unassigned.reason=tied_writer_overlap

The extract contains 165,324 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 30 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- m3-object-array-20261005/field-delta.json: scalar changed[80].before.writer_functions too large for a key-data record
- m3-object-array-20261005/field-delta.json: scalar changed[80].after.writer_functions too large for a key-data record
- m3-object-array-20261005/declarations-after.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-object-array-20261005/manifest.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read
- m3-object-array-20261005/declarations-before.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m3-object-array-20261005.tar.gz.001.csv](m3-object-array-20261005.tar.gz.001.csv), [m3-object-array-20261005.tar.gz.002.csv](m3-object-array-20261005.tar.gz.002.csv), [m3-object-array-20261005.tar.gz.003.csv](m3-object-array-20261005.tar.gz.003.csv), [m3-object-array-20261005.tar.gz.004.csv](m3-object-array-20261005.tar.gz.004.csv), [m3-object-array-20261005.tar.gz.005.csv](m3-object-array-20261005.tar.gz.005.csv), [m3-object-array-20261005.tar.gz.006.csv](m3-object-array-20261005.tar.gz.006.csv), [m3-object-array-20261005.tar.gz.007.csv](m3-object-array-20261005.tar.gz.007.csv), [m3-object-array-20261005.tar.gz.008.csv](m3-object-array-20261005.tar.gz.008.csv), [m3-object-array-20261005.tar.gz.009.csv](m3-object-array-20261005.tar.gz.009.csv), [m3-object-array-20261005.tar.gz.010.csv](m3-object-array-20261005.tar.gz.010.csv), [m3-object-array-20261005.tar.gz.011.csv](m3-object-array-20261005.tar.gz.011.csv), [m3-object-array-20261005.tar.gz.012.csv](m3-object-array-20261005.tar.gz.012.csv), [m3-object-array-20261005.tar.gz.013.csv](m3-object-array-20261005.tar.gz.013.csv), [m3-object-array-20261005.tar.gz.014.csv](m3-object-array-20261005.tar.gz.014.csv), [m3-object-array-20261005.tar.gz.015.csv](m3-object-array-20261005.tar.gz.015.csv), [m3-object-array-20261005.tar.gz.016.csv](m3-object-array-20261005.tar.gz.016.csv), [m3-object-array-20261005.tar.gz.017.csv](m3-object-array-20261005.tar.gz.017.csv), [m3-object-array-20261005.tar.gz.018.csv](m3-object-array-20261005.tar.gz.018.csv), [m3-object-array-20261005.tar.gz.019.csv](m3-object-array-20261005.tar.gz.019.csv), [m3-object-array-20261005.tar.gz.020.csv](m3-object-array-20261005.tar.gz.020.csv), [m3-object-array-20261005.tar.gz.021.csv](m3-object-array-20261005.tar.gz.021.csv), [m3-object-array-20261005.tar.gz.022.csv](m3-object-array-20261005.tar.gz.022.csv), [m3-object-array-20261005.tar.gz.023.csv](m3-object-array-20261005.tar.gz.023.csv), [m3-object-array-20261005.tar.gz.024.csv](m3-object-array-20261005.tar.gz.024.csv), [m3-object-array-20261005.tar.gz.025.csv](m3-object-array-20261005.tar.gz.025.csv), [m3-object-array-20261005.tar.gz.026.csv](m3-object-array-20261005.tar.gz.026.csv), [m3-object-array-20261005.tar.gz.027.csv](m3-object-array-20261005.tar.gz.027.csv), [m3-object-array-20261005.tar.gz.028.csv](m3-object-array-20261005.tar.gz.028.csv).
