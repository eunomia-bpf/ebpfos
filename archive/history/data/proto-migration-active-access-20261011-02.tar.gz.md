# proto-migration-active-access-20261011-02.tar.gz

Recorded 2026-10-10 from `results/proto-migration-active-access-20261011-02.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-active-access/README.md](../../../experiments/proto/archive/runtime/migration-active-access/README.md):

> Analysis, summary, cases,
> states, actor reports, admission,
> attempts, maps, layouts,
> extended migration lesson
> and log-capacity recurrence.
> Compressed raw remains under `results/proto-migration-active-access-20261011-01/`
> and `results/proto-migration-active-access-20261011-02/`.

Recorded command/input/tool observations:

- `proto-migration-active-access-20261011-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-active-access-20261011-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-active-access-20261011-02/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-active-access-20261011-02/committed-diff.log.gz`: +retains the same capacity failure at 6,305 processed instructions. Run
- `proto-migration-active-access-20261011-02/committed-diff.log.gz`: +keeps the failed load, actual errno and both native executions.
- `proto-migration-active-access-20261011-02/commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-active-access/summary.csv
- `proto-migration-active-access-20261011-02/committed-diff.log.gz`: @@ -161,3 +161,28 @@ the missing named starts, independent admissions or any execution result.
- `proto-migration-active-access-20261011-02/committed-diff.log.gz`: compact diagnostics answered this particular missing-result question without
- `proto-migration-active-access-20261011-02/analysis.md.gz`: actual no-migration cohort. [Summary](summary.csv) records 16 wrong held-write
- `proto-migration-active-access-20261011-02/analysis.md.gz`: entries: 128 writes, 128 reads, 64 migration claims (16 fail against active=4),
- `proto-migration-active-access-20261011-02/analysis.md.gz`: active=4 is its failed-claim source result; no EBUSY=16 path is exercised.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 453 regular files and read 305 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-active-access-20261011-02/shared-doc-bases.json.gz: scalar bases.docs/implementation.md too large for a key-data record
- proto-migration-active-access-20261011-02/shared-doc-bases.json.gz: scalar bases.docs/lessons/px2-verifier-log-capacity.md too large for a key-data record
- proto-migration-active-access-20261011-02/shared-doc-bases.json.gz: scalar oldrow too large for a key-data record
- proto-migration-active-access-20261011-02/shared-doc-bases.json.gz: scalar newrow too large for a key-data record
- proto-migration-active-access-20261011-02/committed-diff.log.gz: text exceeded the reader limit; its size is recorded in the CSV
- proto-migration-active-access-20261011-02/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-active-access-20261011-02/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-active-access-20261011-02/compiled/base-1-9-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

140 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-active-access-20261011-02.tar.gz.001.csv](proto-migration-active-access-20261011-02.tar.gz.001.csv), [proto-migration-active-access-20261011-02.tar.gz.002.csv](proto-migration-active-access-20261011-02.tar.gz.002.csv).
