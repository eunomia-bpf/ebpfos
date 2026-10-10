# m3-pointer-array-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-pointer-array-20261005.tar.gz`. Run date 2026-10-05 (name); lane M3; stored allocation 4,403,200 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> The canonical rerun in `results/m3-pointer-array-20261005/` resolves six
> offsets into already observed pointer-array fields and returns one formerly
> named union alias to ambiguity. Resolved offsets move 115 to 120; unresolved
> offsets move 221 to 216. The generated delta names every affected access.
> Merged field accesses reduce the ownership table to 8,915 rows (-6):
> 5,795 candidates (unchanged), 2,272 ambiguous (-6), 848 without writers
> (unchanged). U's 3,325 scalar declaration inputs remain byte-identical.
> All four discovery tests pass, including an ELF32/ELF64 whole-join regression.
> Type hashes, read/write version sets, member functions, exports/imports,
> ops-table assignments and all BusyBox assignments remain unchanged:
> 1,266 components, 15,064 typed imports, 581/1,031 BusyBox assignments.
> No compiled, verifier or composed gain is claimed; latest live upgrade and
> rollback evidence remains the four-vCPU G run cited above.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-pointer-array-20261005/field-delta.json`: added[0].status=ambiguous
- `m3-pointer-array-20261005/field-delta.json`: added[0].reason=unresolved_btf_field
- `m3-pointer-array-20261005/field-delta.json`: removed[0].status=ambiguous
- `m3-pointer-array-20261005/field-ownership.tsv`: outcomes[8913].reason=no_observed_writer
- `m3-pointer-array-20261005/field-ownership.tsv`: outcomes[8914].status=single_source_candidate
- `m3-pointer-array-20261005/field-ownership.tsv`: outcomes[8914].reason=exact_writers_single_source

The extract contains 18,097 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 19 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- m3-pointer-array-20261005/declarations-after.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-pointer-array-20261005/manifest.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read
- m3-pointer-array-20261005/declarations-before.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m3-pointer-array-20261005.tar.gz.001.csv](m3-pointer-array-20261005.tar.gz.001.csv), [m3-pointer-array-20261005.tar.gz.002.csv](m3-pointer-array-20261005.tar.gz.002.csv).
