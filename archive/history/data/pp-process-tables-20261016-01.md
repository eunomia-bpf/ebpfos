# pp-process-tables-20261016-01

Recorded 2026-10-10 from `results/pp-process-tables-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/process-analysis.md](../../archive/experiments/pp-process-versions/process-analysis.md):

> Raw: `results/pp-process-tables-20261016-01/`.
> Phases, outcomes,
> costs. Reproduce with `run.py --process-views
> --reuse-objects PRIOR_SOURCE_RAW --work SMALL_BUILD --out NEW_RAW`, then
> `process_report.py --run NEW_RAW --out EXTRACTS`.

Recorded command/input/tool observations:

- `pp-process-tables-20261016-01/native-source.log.gz`: /* all clang versions usable with the kernel support KASAN ABI version 5 */
- `pp-process-tables-20261016-01/native-source.log.gz`: /* Used for emulating ABI behavior of previous Linux versions: */
- `pp-process-tables-20261016-01/native-source.log.gz`: # version here. It is the same as the clang version, and

Observed results (source statements, including failed attempts):

- `pp-process-tables-20261016-01/native-source.log.gz`: echo "error: $< has been modified." >&2; \
- `pp-process-tables-20261016-01/native-source.log.gz`: $(if $(abs_output),,$(error failed to create output directory "$(output)"))
- `pp-process-tables-20261016-01/native-source.log.gz`: $(error GNU Make >= 4.0 is required. Your Make version is $(MAKE_VERSION))
- `pp-process-tables-20261016-01/native-source.log.gz`: $(error targets prefixed with '__' are only for internal use))
- `pp-process-tables-20261016-01/native/kernel.log.gz`: [    2.723111] process-worker (84) used greatest stack depth: 13560 bytes left
- `pp-process-tables-20261016-01/native/kernel.log.gz`: [    2.740149] process-worker (92) used greatest stack depth: 13304 bytes left
- `pp-process-tables-20261016-01/native/kernel.log.gz`: [    2.741053] process-worker (93) used greatest stack depth: 13296 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 74 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-process-tables-20261016-01/compiled/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-process-tables-20261016-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-process-tables-20261016-01/compiled/costs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-process-tables-20261016-01/native/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-process-tables-20261016-01/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-process-tables-20261016-01/native/costs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [pp-process-tables-20261016-01.001.csv](pp-process-tables-20261016-01.001.csv), [pp-process-tables-20261016-01.002.csv](pp-process-tables-20261016-01.002.csv), [pp-process-tables-20261016-01.003.csv](pp-process-tables-20261016-01.003.csv).
