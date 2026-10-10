# u-owned-fields-20261004.tar.gz

Recorded 2026-10-10 from `results/u-owned-fields-20261004.tar.gz`. Run date 2026-10-04 (name); lane U; stored allocation 4,440,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> `field_declaration.py` joins M3's field-level `field-ownership.tsv`, its
> versioned manifest and the matching image's raw BTF. It emits **3,325**
> syscall-program scalar field candidates
> with the component, exact BTF type ID and layout version, field name, byte
> offset, byte size and writer source. It omits ambiguous field owners,
> pointer or aggregate fields, bitfields, duplicate names, mismatched offsets,
> and fields without one writer source. The exact-image table and generation
> output are in `results/u-owned-fields-20261004/`. Its exclusion test passed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-owned-fields-20261004/declarations-with-writers.tsv`: rows=3326
- `u-owned-fields-20261004/program-fields.tsv`: rows=315
- `u-owned-fields-20261004/declarations-m3.tsv`: rows=3326
- `u-owned-fields-20261004/ownership-committed.tsv`: counts.reason.exact_writers_single_source=5800
- `u-owned-fields-20261004/ownership-committed.tsv`: counts.reason.no_observed_writer=848
- `u-owned-fields-20261004/field-join-summary.json`: stock_admitted=224

The extract contains 3,255 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

Extraction limitations; raw is retained for further review:

- u-owned-fields-20261004/declarations-with-writers.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-owned-fields-20261004/declarations-m3.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-owned-fields-20261004/declarations.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-owned-fields-20261004/manifest-committed.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read

CSV extracts: [u-owned-fields-20261004.tar.gz.001.csv](u-owned-fields-20261004.tar.gz.001.csv).
