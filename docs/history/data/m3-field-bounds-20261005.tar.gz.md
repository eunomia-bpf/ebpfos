# m3-field-bounds-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-field-bounds-20261005.tar.gz`. Run date 2026-10-05 (name); lane M3; stored allocation 4,767,744 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> The canonical rerun in `results/m3-field-bounds-20261005/` renames 1,362 exact
> records and retains 119,366 unchanged; 35 additional bulk records no longer
> collapse under an incorrect shared field name. Candidate components move
> 1,266 to 1,264 (815 single-source, 440 shared, nine table-only), typed imports
> 15,064 to 15,033. Assigned tables move 1,004 to 1,005, of which 1,003 are
> BTF-typed. BusyBox coverage stays 581/1,031; multiple assignments fall 248 to
> 246. All BTF hashes are unchanged. The generated field table has 8,922 rows:
> 5,789 owner candidates (-6), 2,287 ambiguous (+15), 846 without writers (-2).
> U's 3,325 scalar inputs are byte-identical. Nominal out-of-bounds offsets
> move 61 to 335; variable-sized tails and other object instances may be valid
> natively, so these are unassigned layout evidence, not native memory errors.
> Generated record, field, component and BusyBox deltas retain the changes.
> The corrected TSV replaces its previous input in `.build/m3-discovery-inputs/`;
> the temporary duplicate is removed. This changes static candidate evidence,
> with no compiled, verifier or composed gain. Latest four-vCPU G evidence
> remains `results/m3-bulk-ownership-20261004/kvm/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-field-bounds-20261005/test-before.log`: AssertionError: {'head': 'head', 'padding': 'head', 'tail': 'tail', 'one_past': 'tail', 'empty_member': 'empty', 'flex_base': 'data', 'flex_interior': 'data'}
- `m3-field-bounds-20261005/manifest.json.gz`: callback_registrations[1].status=btf_type_mismatch
- `m3-field-bounds-20261005/component-delta.json`: changed_components[22].fields.field_accesses.before.role_count.readers[0]=ebpfos_executor_root_bundle_release
- `m3-field-bounds-20261005/component-delta.json`: changed_components[22].fields.field_accesses.before.role_count.readers[1]=ebpfos_executor_root_commit
- `m3-field-bounds-20261005/component-delta.json`: changed_components[22].fields.field_accesses.before.role_count.readers[2]=ebpfos_executor_root_publish_ioctl
- `m3-field-bounds-20261005/field-ownership.tsv`: outcomes[8921].reason=exact_writers_single_source
- `m3-field-bounds-20261005.tar.gz:artifact-counts`: regular_files=28
- `m3-field-bounds-20261005.tar.gz:artifact-counts`: member_bytes=11801636

The extract contains 244,184 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 28 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m3-field-bounds-20261005/declarations-after.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-field-bounds-20261005/declarations-before.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-field-bounds-20261005.tar.gz.001.csv](m3-field-bounds-20261005.tar.gz.001.csv), [m3-field-bounds-20261005.tar.gz.002.csv](m3-field-bounds-20261005.tar.gz.002.csv), [m3-field-bounds-20261005.tar.gz.003.csv](m3-field-bounds-20261005.tar.gz.003.csv), [m3-field-bounds-20261005.tar.gz.004.csv](m3-field-bounds-20261005.tar.gz.004.csv), [m3-field-bounds-20261005.tar.gz.005.csv](m3-field-bounds-20261005.tar.gz.005.csv), [m3-field-bounds-20261005.tar.gz.006.csv](m3-field-bounds-20261005.tar.gz.006.csv), [m3-field-bounds-20261005.tar.gz.007.csv](m3-field-bounds-20261005.tar.gz.007.csv), [m3-field-bounds-20261005.tar.gz.008.csv](m3-field-bounds-20261005.tar.gz.008.csv), [m3-field-bounds-20261005.tar.gz.009.csv](m3-field-bounds-20261005.tar.gz.009.csv), [m3-field-bounds-20261005.tar.gz.010.csv](m3-field-bounds-20261005.tar.gz.010.csv), [m3-field-bounds-20261005.tar.gz.011.csv](m3-field-bounds-20261005.tar.gz.011.csv), [m3-field-bounds-20261005.tar.gz.012.csv](m3-field-bounds-20261005.tar.gz.012.csv), [m3-field-bounds-20261005.tar.gz.013.csv](m3-field-bounds-20261005.tar.gz.013.csv), [m3-field-bounds-20261005.tar.gz.014.csv](m3-field-bounds-20261005.tar.gz.014.csv), [m3-field-bounds-20261005.tar.gz.015.csv](m3-field-bounds-20261005.tar.gz.015.csv), [m3-field-bounds-20261005.tar.gz.016.csv](m3-field-bounds-20261005.tar.gz.016.csv), [m3-field-bounds-20261005.tar.gz.017.csv](m3-field-bounds-20261005.tar.gz.017.csv), [m3-field-bounds-20261005.tar.gz.018.csv](m3-field-bounds-20261005.tar.gz.018.csv), [m3-field-bounds-20261005.tar.gz.019.csv](m3-field-bounds-20261005.tar.gz.019.csv), [m3-field-bounds-20261005.tar.gz.020.csv](m3-field-bounds-20261005.tar.gz.020.csv), [m3-field-bounds-20261005.tar.gz.021.csv](m3-field-bounds-20261005.tar.gz.021.csv), [m3-field-bounds-20261005.tar.gz.022.csv](m3-field-bounds-20261005.tar.gz.022.csv), [m3-field-bounds-20261005.tar.gz.023.csv](m3-field-bounds-20261005.tar.gz.023.csv), [m3-field-bounds-20261005.tar.gz.024.csv](m3-field-bounds-20261005.tar.gz.024.csv), [m3-field-bounds-20261005.tar.gz.025.csv](m3-field-bounds-20261005.tar.gz.025.csv), [m3-field-bounds-20261005.tar.gz.026.csv](m3-field-bounds-20261005.tar.gz.026.csv), [m3-field-bounds-20261005.tar.gz.027.csv](m3-field-bounds-20261005.tar.gz.027.csv), [m3-field-bounds-20261005.tar.gz.028.csv](m3-field-bounds-20261005.tar.gz.028.csv), [m3-field-bounds-20261005.tar.gz.029.csv](m3-field-bounds-20261005.tar.gz.029.csv), [m3-field-bounds-20261005.tar.gz.030.csv](m3-field-bounds-20261005.tar.gz.030.csv), [m3-field-bounds-20261005.tar.gz.031.csv](m3-field-bounds-20261005.tar.gz.031.csv), [m3-field-bounds-20261005.tar.gz.032.csv](m3-field-bounds-20261005.tar.gz.032.csv).
