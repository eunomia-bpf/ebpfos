# m3-field-ownership-20261004.tar.gz

Recorded 2026-10-10 from `results/m3-field-ownership-20261004.tar.gz`. Run date 2026-10-04 (name); lane M3; stored allocation 3,817,472 bytes.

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

- `m3-field-ownership-20261004/summary.json`: ambiguous_reasons.multiple_writer_sources=2054
- `m3-field-ownership-20261004/summary.json`: ambiguous_reasons.unresolved_btf_field=240
- `m3-field-ownership-20261004/summary.json`: rows=8941

The extract contains 7 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m3-field-ownership-20261004/manifest.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read

CSV extracts: [m3-field-ownership-20261004.tar.gz.001.csv](m3-field-ownership-20261004.tar.gz.001.csv).
