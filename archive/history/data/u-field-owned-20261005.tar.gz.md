# u-field-owned-20261005.tar.gz

Recorded 2026-10-10 from `results/u-field-owned-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 131,072 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/FIELD-OWNERSHIP-BOUNDARY.md](../../archive/experiments/u-imports/FIELD-OWNERSHIP-BOUNDARY.md):

> Raw outputs are in `results/u-field-owned-20261005/` (`candidates-before.tsv`,
> `candidates-after.tsv`, `load-before/`, `load-after/`). The test is
> `test_field_authority.py`. The latest four-vCPU KVM admission result remains
> **13/1,031 compiled, 6 stock-verifier admitted, composed unmeasured**;
> this change does not alter that run because its canonical configuration did
> not pass an M3 ownership table to the loader. The candidate rows cannot
> authorize the four observed read-only field failures. An established owner
> declaration is needed before those writes can be retried.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-field-owned-20261005/candidates-before.tsv`: rows=48
- `u-field-owned-20261005/load-after/programs.tsv`: rows=0
- `u-field-owned-20261005/load-before/14152.tsv`: rows=1
- `u-field-owned-20261005/candidates-after.tsv`: counts.ownership_status.single_source_candidate=48
- `u-field-owned-20261005.tar.gz:artifact-counts`: regular_files=29
- `u-field-owned-20261005.tar.gz:artifact-counts`: member_bytes=368721

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 29 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-field-owned-20261005.tar.gz.001.csv](u-field-owned-20261005.tar.gz.001.csv).
