# pp-rt-regression-20261016-01

Recorded 2026-10-10 from `results/pp-rt-regression-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is pp rt regression 20261016 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `pp-rt-regression-20261016-01/native-source.log.gz`: /* all clang versions usable with the kernel support KASAN ABI version 5 */
- `pp-rt-regression-20261016-01/native-source.log.gz`: /* Used for emulating ABI behavior of previous Linux versions: */
- `pp-rt-regression-20261016-01/native-source.log.gz`: # version here. It is the same as the clang version, and

Observed results (source statements, including failed attempts):

- `pp-rt-regression-20261016-01/native-source.log.gz`: echo "error: $< has been modified." >&2; \
- `pp-rt-regression-20261016-01/native-source.log.gz`: $(if $(abs_output),,$(error failed to create output directory "$(output)"))
- `pp-rt-regression-20261016-01/native-source.log.gz`: $(error GNU Make >= 4.0 is required. Your Make version is $(MAKE_VERSION))
- `pp-rt-regression-20261016-01/native-source.log.gz`: $(error targets prefixed with '__' are only for internal use))
- `pp-rt-regression-20261016-01/compiled/kernel.log.gz`: [    3.389472] busybox (70) used greatest stack depth: 13848 bytes left
- `pp-rt-regression-20261016-01/compiled/kernel.log.gz`: [    3.414686] busybox (74) used greatest stack depth: 13696 bytes left
- `pp-rt-regression-20261016-01/compiled/kernel.log.gz`: [    4.384409] process-worker (87) used greatest stack depth: 12848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 145 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-rt-regression-20261016-01/compiled/manager-133.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-regression-20261016-01/compiled/manager-135.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-regression-20261016-01/compiled/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-rt-regression-20261016-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-regression-20261016-01/compiled/shared.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-rt-regression-20261016-01/compiled/shared.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-regression-20261016-01/compiled/costs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-regression-20261016-01/compiled/manager-125.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-rt-regression-20261016-01.001.csv](pp-rt-regression-20261016-01.001.csv), [pp-rt-regression-20261016-01.002.csv](pp-rt-regression-20261016-01.002.csv), [pp-rt-regression-20261016-01.003.csv](pp-rt-regression-20261016-01.003.csv).
