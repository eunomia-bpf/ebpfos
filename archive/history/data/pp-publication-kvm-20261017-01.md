# pp-publication-kvm-20261017-01

Recorded 2026-10-10 from `results/pp-publication-kvm-20261017-01`. Run date 2026-10-17 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [archive/experiments/pp-process-versions/publication-analysis.md](../../archive/experiments/pp-process-versions/publication-analysis.md).

Recorded command/input/tool observations:

- `pp-publication-kvm-20261017-01/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `pp-publication-kvm-20261017-01/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-publication-kvm-20261017-01/compiled/summary.json.gz`: load_failures=0
- `pp-publication-kvm-20261017-01/compiled/summary.json.gz`: cold_failures=0
- `pp-publication-kvm-20261017-01/build-retirement.json.gz`: total_allocated_regular_file_bytes=1102913536
- `pp-publication-kvm-20261017-01/baseline.json.gz`: [0].status=emitted
- `pp-publication-kvm-20261017-01/baseline.json.gz`: [0].site.status=prepared
- `pp-publication-kvm-20261017-01/native/summary.json.gz`: offered_cold_failures=0
- `pp-publication-kvm-20261017-01/native/summary.json.gz`: errors=0
- `pp-publication-kvm-20261017-01/native/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,951 regular files and read 2,229 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-publication-kvm-20261017-01/compiled/manager-7551.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-publication-kvm-20261017-01/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-publication-kvm-20261017-01/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-publication-kvm-20261017-01/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-publication-kvm-20261017-01/compiled/aligned.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-publication-kvm-20261017-01/compiled/aligned.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-publication-kvm-20261017-01/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-publication-kvm-20261017-01/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-publication-kvm-20261017-01.001.csv](pp-publication-kvm-20261017-01.001.csv), [pp-publication-kvm-20261017-01.002.csv](pp-publication-kvm-20261017-01.002.csv), [pp-publication-kvm-20261017-01.003.csv](pp-publication-kvm-20261017-01.003.csv), [pp-publication-kvm-20261017-01.004.csv](pp-publication-kvm-20261017-01.004.csv), [pp-publication-kvm-20261017-01.005.csv](pp-publication-kvm-20261017-01.005.csv).
