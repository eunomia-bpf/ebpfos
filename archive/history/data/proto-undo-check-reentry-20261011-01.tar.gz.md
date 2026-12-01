# proto-undo-check-reentry-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-undo-check-reentry-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/undo-check-reentry/README.md](../../../experiments/proto/archive/runtime/undo-check-reentry/README.md):

> Analysis, summary, cases,
> stages, maps, layouts,
> admission, attempts and
> extended lesson.
> Compressed raw: `results/proto-undo-check-reentry-20261011-01/`.
> The first build and both real KVM boots succeed. All expected -7 insertion
> errors remain in the extract; compressed raw is retained and untracked.

Recorded command/input/tool observations:

- `proto-undo-check-reentry-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-undo-check-reentry-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-undo-check-reentry-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-undo-check-reentry-20261011-01/analysis.md.gz`: The insertion-failed phase retains the error before the next operation
- `proto-undo-check-reentry-20261011-01/analysis.md.gz`: no failed build, timeout or rejected load precedes them. No guest module or
- `proto-undo-check-reentry-20261011-01/README.md.gz`: a separate invocation of the same stock-admitted TC program. A separate
- `proto-undo-check-reentry-20261011-01/README.md.gz`: **Result.** All 16 saved-comparison trials per guest check original identity
- `proto-undo-check-reentry-20261011-01/README.md.gz`: **What it teaches.** Saving a comparison result does not retain the object
- `proto-undo-check-reentry-20261011-01/analysis.md.gz`: This is explicit fixture code, not a compiler pass. The native oracle uses
- `proto-undo-check-reentry-20261011-01/analysis.md.gz`: remain open. The comparison result is a scalar, not an owned reference or

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 447 regular files and read 297 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-undo-check-reentry-20261011-01/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-undo-check-reentry-20261011-01/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-undo-check-reentry-20261011-01/compiled/base-1-9-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-undo-check-reentry-20261011-01/compiled/base-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-undo-check-reentry-20261011-01/compiled/base-3-7-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-undo-check-reentry-20261011-01/compiled/base-0-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-undo-check-reentry-20261011-01/compiled/base-3-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-undo-check-reentry-20261011-01/compiled/base-0-8-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

135 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-undo-check-reentry-20261011-01.tar.gz.001.csv](proto-undo-check-reentry-20261011-01.tar.gz.001.csv).
