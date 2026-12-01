# pp-argument-integration-20261016-02

Recorded 2026-10-10 from `results/pp-argument-integration-20261016-02`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/argument-analysis.md](../../archive/experiments/pp-process-versions/argument-analysis.md):

> The final separate native/compiled four-vCPU/2GiB KVM pair passes the existing
> process workload with all272 selected shared RT bindings active, including
> 230 scheduler functions. All272 restore;2,062 entry-byte checks pass and36
> compiled BusyBox blocks match the native output. Two capability-free UID1000
> BusyBox-launched groups use three memory-policy versions, including the
> VMA-field policy. Per guest,96 process updates/776 requests pass392 settled
> and384 racing checks, with128 ambiguous races kept ambiguous, plus64MiB of
> alias reads. The additional24 field decisions,12 shared-alias and12 private
> COW checks pass. Raw: `results/pp-argument-integration-20261016-02/`.
> Shared bindings,
> concurrency,
> field cases.

Recorded command/input/tool observations:

- `pp-argument-integration-20261016-02/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `pp-argument-integration-20261016-02/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-argument-integration-20261016-02/compiled/summary.json.gz`: load_failures=0
- `pp-argument-integration-20261016-02/compiled/summary.json.gz`: cold_failures=0
- `pp-argument-integration-20261016-02/build-retirement.json.gz`: total_bytes=2155782144
- `pp-argument-integration-20261016-02/baseline.json.gz`: [0].status=emitted
- `pp-argument-integration-20261016-02/baseline.json.gz`: [0].site.status=prepared
- `pp-argument-integration-20261016-02/native/summary.json.gz`: offered_cold_failures=0
- `pp-argument-integration-20261016-02/native/summary.json.gz`: errors=0
- `pp-argument-integration-20261016-02/native/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,937 regular files and read 2,232 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-argument-integration-20261016-02/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-argument-integration-20261016-02/compiled/manager-7778.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-argument-integration-20261016-02/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-argument-integration-20261016-02/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-argument-integration-20261016-02/compiled/aligned.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-argument-integration-20261016-02/compiled/aligned.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-argument-integration-20261016-02/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-argument-integration-20261016-02/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-argument-integration-20261016-02.001.csv](pp-argument-integration-20261016-02.001.csv), [pp-argument-integration-20261016-02.002.csv](pp-argument-integration-20261016-02.002.csv), [pp-argument-integration-20261016-02.003.csv](pp-argument-integration-20261016-02.003.csv), [pp-argument-integration-20261016-02.004.csv](pp-argument-integration-20261016-02.004.csv), [pp-argument-integration-20261016-02.005.csv](pp-argument-integration-20261016-02.005.csv).
