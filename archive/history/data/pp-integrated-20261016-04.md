# pp-integrated-20261016-04

Recorded 2026-10-10 from `results/pp-integrated-20261016-04`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/integrated-analysis.md](../../archive/experiments/pp-process-versions/integrated-analysis.md):

> Shared runtime,
> process calls,
> updates, costs,
> rebase, image types
> and adjacent tables are the extracts. Execution tables reproduce with
> `integrated_report.py --run results/pp-integrated-20261016-05 --out <directory>`;
> image/rebase tables with `integrated_image_report.py --image-run
> results/pp-integrated-image-20261016-02 --rt-image
> results/rt-export-symbol-20261016-01/execution-image/vmlinux --rebase-run
> results/pp-integrated-20261016-04 --out <directory>`.

Recorded command/input/tool observations:

- `pp-integrated-20261016-04/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `pp-integrated-20261016-04/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-integrated-20261016-04/compiled/summary.json.gz`: load_failures=0
- `pp-integrated-20261016-04/compiled/summary.json.gz`: cold_failures=0
- `pp-integrated-20261016-04/baseline.json.gz`: [0].status=emitted
- `pp-integrated-20261016-04/baseline.json.gz`: [0].site.status=prepared
- `pp-integrated-20261016-04/baseline.json.gz`: [1].status=emitted
- `pp-integrated-20261016-04/native/summary.json.gz`: offered_cold_failures=0
- `pp-integrated-20261016-04/native/summary.json.gz`: errors=0
- `pp-integrated-20261016-04/native/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,909 regular files and read 2,218 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-integrated-20261016-04/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-integrated-20261016-04/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-integrated-20261016-04/compiled/manager-7552.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-integrated-20261016-04/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-integrated-20261016-04/compiled/aligned.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-integrated-20261016-04/compiled/aligned.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-integrated-20261016-04/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-integrated-20261016-04/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-integrated-20261016-04.001.csv](pp-integrated-20261016-04.001.csv), [pp-integrated-20261016-04.002.csv](pp-integrated-20261016-04.002.csv), [pp-integrated-20261016-04.003.csv](pp-integrated-20261016-04.003.csv), [pp-integrated-20261016-04.004.csv](pp-integrated-20261016-04.004.csv), [pp-integrated-20261016-04.005.csv](pp-integrated-20261016-04.005.csv).
