# m3-field-ownership-20261004.tar.gz

Recorded 2026-10-10 from `results/m3-field-ownership-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M3; stored allocation 3,817,472 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> U reads the generated TSV and selects only `single_source_candidate` rows
> for the component and layout version. Ambiguous rows retain no selected owner. Field write
> declarations still need the target image's BTF offsets, sizes and types
> checked; these rows are analysis data and do not themselves grant writes.
> `FIELD-OWNERSHIP.md` reports the generated status counts. Raw summary, tests
> and the unchanged canonical census rerun are in
> `results/m3-field-ownership-20261004/`. The latest executed G upgrade remains
> `results/m3-bulk-ownership-20261004/kvm/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-field-ownership-20261004/manifest.json.gz`: callback_registrations[1].status=btf_type_mismatch
- `m3-field-ownership-20261004/manifest.json.gz`: callback_registrations[2].status=btf_type_mismatch
- `m3-field-ownership-20261004/manifest.json.gz`: callback_registrations[0].status=typed
- `m3-field-ownership-20261004/summary.json`: rows=8941
- `m3-field-ownership-20261004.tar.gz:artifact-counts`: regular_files=6
- `m3-field-ownership-20261004.tar.gz:artifact-counts`: member_bytes=3835659

The extract contains 168,859 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-field-ownership-20261004.tar.gz.001.csv](m3-field-ownership-20261004.tar.gz.001.csv), [m3-field-ownership-20261004.tar.gz.002.csv](m3-field-ownership-20261004.tar.gz.002.csv), [m3-field-ownership-20261004.tar.gz.003.csv](m3-field-ownership-20261004.tar.gz.003.csv), [m3-field-ownership-20261004.tar.gz.004.csv](m3-field-ownership-20261004.tar.gz.004.csv), [m3-field-ownership-20261004.tar.gz.005.csv](m3-field-ownership-20261004.tar.gz.005.csv), [m3-field-ownership-20261004.tar.gz.006.csv](m3-field-ownership-20261004.tar.gz.006.csv), [m3-field-ownership-20261004.tar.gz.007.csv](m3-field-ownership-20261004.tar.gz.007.csv), [m3-field-ownership-20261004.tar.gz.008.csv](m3-field-ownership-20261004.tar.gz.008.csv), [m3-field-ownership-20261004.tar.gz.009.csv](m3-field-ownership-20261004.tar.gz.009.csv), [m3-field-ownership-20261004.tar.gz.010.csv](m3-field-ownership-20261004.tar.gz.010.csv), [m3-field-ownership-20261004.tar.gz.011.csv](m3-field-ownership-20261004.tar.gz.011.csv), [m3-field-ownership-20261004.tar.gz.012.csv](m3-field-ownership-20261004.tar.gz.012.csv), [m3-field-ownership-20261004.tar.gz.013.csv](m3-field-ownership-20261004.tar.gz.013.csv), [m3-field-ownership-20261004.tar.gz.014.csv](m3-field-ownership-20261004.tar.gz.014.csv), [m3-field-ownership-20261004.tar.gz.015.csv](m3-field-ownership-20261004.tar.gz.015.csv), [m3-field-ownership-20261004.tar.gz.016.csv](m3-field-ownership-20261004.tar.gz.016.csv), [m3-field-ownership-20261004.tar.gz.017.csv](m3-field-ownership-20261004.tar.gz.017.csv), [m3-field-ownership-20261004.tar.gz.018.csv](m3-field-ownership-20261004.tar.gz.018.csv), [m3-field-ownership-20261004.tar.gz.019.csv](m3-field-ownership-20261004.tar.gz.019.csv), [m3-field-ownership-20261004.tar.gz.020.csv](m3-field-ownership-20261004.tar.gz.020.csv), [m3-field-ownership-20261004.tar.gz.021.csv](m3-field-ownership-20261004.tar.gz.021.csv), [m3-field-ownership-20261004.tar.gz.022.csv](m3-field-ownership-20261004.tar.gz.022.csv), [m3-field-ownership-20261004.tar.gz.023.csv](m3-field-ownership-20261004.tar.gz.023.csv).
