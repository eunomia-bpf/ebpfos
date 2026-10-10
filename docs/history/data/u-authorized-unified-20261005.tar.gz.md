# u-authorized-unified-20261005.tar.gz

Recorded 2026-10-10 from `results/u-authorized-unified-20261005.tar.gz`. Run date 2026-10-05 (name); lane U; stored allocation 163,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> On a matching-image two-root diagnostic, raw tracepoint registration had
> zero eligible imports. `arch_align_stack` hit an unavailable source-less
> native import and emitted no unit; `rw_verify_area` emitted and compiled one
> object. Stopping traversal at the first unavailable import reduced the
> discarded root's visited closure from 35,004 to 1,174 definitions without
> changing that 1/2 build result. Raw:
> `results/u-authorized-unified-20261005/round-short/`. This is a host build;
> no guest admission or composed execution was run. The last full unified
> checkpoint remains 369 built with admission and composition unmeasured;
> historical exact-image cut remains 891 compiled / 224 admitted.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-authorized-unified-20261005/round-short/outcomes.tsv`: counts.first_failure_stage.extract=1
- `u-authorized-unified-20261005/round-short/outcomes.tsv`: counts.first_failure_stage.=1
- `u-authorized-unified-20261005/field-load/14152.tsv`: rows=1
- `u-authorized-unified-20261005/field-load/13070.tsv`: rows=1
- `u-authorized-unified-20261005/field-load/12247.tsv`: rows=1
- `u-authorized-unified-20261005/fields.tsv`: rows=423
- `u-authorized-unified-20261005.tar.gz:artifact-counts`: regular_files=220
- `u-authorized-unified-20261005.tar.gz:artifact-counts`: member_bytes=769633

The extract contains 8,416 observation/field/table rows from 174 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 220 regular files and read 197 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-authorized-unified-20261005/field-load/14152.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authorized-unified-20261005/field-load/13070.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authorized-unified-20261005/field-load/12247.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authorized-unified-20261005/field-load/12595.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authorized-unified-20261005/field-load/13499.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authorized-unified-20261005/field-load/13218.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authorized-unified-20261005/field-load/13061.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authorized-unified-20261005/field-load/3442.tsv: no unambiguous named header; cells retained by position, column meanings need review

160 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-authorized-unified-20261005.tar.gz.001.csv](u-authorized-unified-20261005.tar.gz.001.csv).
