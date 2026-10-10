# m3-exact-forwarding-20261004.tar.gz

Recorded 2026-10-10 from `results/m3-exact-forwarding-20261004.tar.gz`. Run date 2026-10-04 (name); lane M3; stored allocation 5,062,656 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> The whole canonical IR rerun in `results/m3-exact-forwarding-20261004/`
> removes 17 unsupported exact-access records (five distinct field/function/direction
> relations) and six component read-version entries. Component, table, import
> and BusyBox counts stay unchanged. Field owner candidates move from 5,799 to
> 5,800; ambiguity moves from 2,294 to 2,293 when the unproved competing writer is
> removed. These remain static candidates, not write authority. The generated
> record, access and field deltas retain the affected functions without a
> hand-maintained list. All BTF versions are unchanged, so the latest existing
> four-vCPU G migration/rollback evidence still applies to those layouts.
> No new runtime or verifier gain is claimed. The corrected ownership TSV
> replaces its superseded input in `.build/m3-discovery-inputs/ownership/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-exact-forwarding-20261004/baseline-test.log`: AssertionError: {'chain', 'exact', 'may_alias', 'atomic_clobber'}
- `m3-exact-forwarding-20261004/field-delta.json`: [0].before.status=ambiguous
- `m3-exact-forwarding-20261004/field-delta.json`: [0].before.reason=multiple_writer_sources
- `m3-exact-forwarding-20261004/field-delta.json`: [0].after.status=single_source_candidate
- `m3-exact-forwarding-20261004/field-ownership.tsv`: counts.reason.unresolved_btf_field=240
- `m3-exact-forwarding-20261004/field-ownership.tsv`: counts.reason.exact_writers_single_source=5800
- `m3-exact-forwarding-20261004/field-ownership.tsv`: counts.reason.no_observed_writer=848

The extract contains 9,857 observation/field/table rows from 22 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m3-exact-forwarding-20261004/manifest.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read
- m3-exact-forwarding-20261004/views/callback-registrations.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-exact-forwarding-20261004/views/unresolved-imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-exact-forwarding-20261004/views/cross-imports.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m3-exact-forwarding-20261004.tar.gz.001.csv](m3-exact-forwarding-20261004.tar.gz.001.csv), [m3-exact-forwarding-20261004.tar.gz.002.csv](m3-exact-forwarding-20261004.tar.gz.002.csv).
