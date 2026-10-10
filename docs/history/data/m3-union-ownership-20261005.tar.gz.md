# m3-union-ownership-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-union-ownership-20261005.tar.gz`. Run date 2026-10-05 (name); lane M3; stored allocation 4,403,200 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> `results/m3-union-ownership-20261005/` contains the canonical rerun and
> generated field delta. Four fields acquire an explicit overlap reason;
> two previous candidates lose their selected owner. The 8,921 rows now contain
> 5,796 candidates (-2), 2,277 ambiguous (+2) and 848 without writers (unchanged).
> U's current generator still emits 3,325 scalar declaration inputs: the two
> removed candidates were aggregate fields, which U already excludes.
> The complete manifest is unchanged: 1,266 components, 15,064 typed imports,
> 581/1,031 BusyBox assignments and the same BTF hashes. This step adds no
> compiled or composed functions; latest real four-vCPU G upgrade/rollback
> evidence remains `results/m3-bulk-ownership-20261004/kvm/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-union-ownership-20261005/field-delta.json`: [0].before.status=ambiguous
- `m3-union-ownership-20261005/field-delta.json`: [0].before.reason=multiple_writer_sources
- `m3-union-ownership-20261005/field-delta.json`: [0].after.status=ambiguous
- `m3-union-ownership-20261005/field-ownership.tsv`: outcomes[8919].reason=no_observed_writer
- `m3-union-ownership-20261005/field-ownership.tsv`: outcomes[8920].status=single_source_candidate
- `m3-union-ownership-20261005/field-ownership.tsv`: outcomes[8920].reason=exact_writers_single_source

The extract contains 18,050 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- m3-union-ownership-20261005/declarations-after.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-union-ownership-20261005/excluded-declarations.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-union-ownership-20261005/manifest.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read
- m3-union-ownership-20261005/declarations-before.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m3-union-ownership-20261005.tar.gz.001.csv](m3-union-ownership-20261005.tar.gz.001.csv), [m3-union-ownership-20261005.tar.gz.002.csv](m3-union-ownership-20261005.tar.gz.002.csv).
