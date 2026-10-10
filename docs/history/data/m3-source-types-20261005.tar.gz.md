# m3-source-types-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-source-types-20261005.tar.gz`. Run date 2026-10-05 (name); lane M3; stored allocation 10,760,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> The regression reproduces the folded-name error, conflicting views, layout
> mismatches and empty debug locations; all eight E2 and four discovery tests
> pass. The first whole-IR run exposed a null debug location and crashed;
> its partial inventory was discarded, a guard/regression added, and the
> complete pass rerun. The successful raw run is
> `results/m3-source-types-20261005/`, including the original failure log.
> The compression-table writes formerly grouped under `acpi_subtable_header`
> now use the source `HUF_DEltX1` type. All data and deltas are generated.

Recorded command/input/tool observations:

- `m3-source-types-20261005/ownership-null-debug-failure.log`: 0.	Program arguments: opt -load-pass-plugin=.build/m3-source-types/ownership.so -passes=default<O0> -disable-output /workspaces/canonical/20261004-f696333e3/linked-ir.bc

Observed results (source statements, including failed attempts):

- `m3-source-types-20261005/field-delta.json`: ('trace_event_raw_bpf_xdp_link_attach_failed', 'e737a980753885def9accce9bd70bf7eedd3850dc5884199a6bd09fafa08a1c2', '__data_loc_msg').before=null
- `m3-source-types-20261005/field-delta.json`: ('trace_event_raw_bpf_xdp_link_attach_failed', 'e737a980753885def9accce9bd70bf7eedd3850dc5884199a6bd09fafa08a1c2', '__data_loc_msg').after.object_type=trace_event_raw_bpf_xdp_link_attach_failed
- `m3-source-types-20261005/field-delta.json`: ('FSE_DState_t', '1090018cb67bb85fdfdc7c951dfd7d90868d82163183be09cb773111f236505a', 'state').after.status=single_source_candidate
- `m3-source-types-20261005/field-delta.json`: ('FSE_DState_t', '1090018cb67bb85fdfdc7c951dfd7d90868d82163183be09cb773111f236505a', 'state').after.reason=exact_writers_single_source
- `m3-source-types-20261005/field-delta.json`: ('FSE_DState_t', '1090018cb67bb85fdfdc7c951dfd7d90868d82163183be09cb773111f236505a', 'table').after.status=ambiguous
- `m3-source-types-20261005/field-ownership.tsv`: outcomes[9706].reason=ambiguous_source_type
- `m3-source-types-20261005/field-ownership.tsv`: outcomes[9707].status=single_source_candidate
- `m3-source-types-20261005/field-ownership.tsv`: outcomes[9707].reason=exact_writers_single_source

The extract contains 67,869 observation/field/table rows from 33 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 43 regular files and read 43 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- m3-source-types-20261005/field-delta.json: scalar ('list_head', '6475eaae3cb815a5fe0a02935fde685cd83169ac684d2830ecdd165f8931382c', 'prev').before.writer_functions too large for a key-data record
- m3-source-types-20261005/components-delta.json: 60698190 bytes of text not read
- m3-source-types-20261005/declarations-added.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-source-types-20261005/declarations-after.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-source-types-20261005/manifest.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read
- m3-source-types-20261005/views/callback-registrations.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-source-types-20261005/views/unresolved-imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-source-types-20261005/views/cross-imports.tsv: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m3-source-types-20261005.tar.gz.001.csv](m3-source-types-20261005.tar.gz.001.csv), [m3-source-types-20261005.tar.gz.002.csv](m3-source-types-20261005.tar.gz.002.csv), [m3-source-types-20261005.tar.gz.003.csv](m3-source-types-20261005.tar.gz.003.csv), [m3-source-types-20261005.tar.gz.004.csv](m3-source-types-20261005.tar.gz.004.csv), [m3-source-types-20261005.tar.gz.005.csv](m3-source-types-20261005.tar.gz.005.csv), [m3-source-types-20261005.tar.gz.006.csv](m3-source-types-20261005.tar.gz.006.csv), [m3-source-types-20261005.tar.gz.007.csv](m3-source-types-20261005.tar.gz.007.csv), [m3-source-types-20261005.tar.gz.008.csv](m3-source-types-20261005.tar.gz.008.csv), [m3-source-types-20261005.tar.gz.009.csv](m3-source-types-20261005.tar.gz.009.csv), [m3-source-types-20261005.tar.gz.010.csv](m3-source-types-20261005.tar.gz.010.csv).
