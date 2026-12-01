# proto-migration-access-reservation-retry-20261011-02.tar.gz

Recorded 2026-10-10 from `results/proto-migration-access-reservation-retry-20261011-02.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-access-reservation-retry/analysis.md](../../../experiments/proto/archive/runtime/migration-access-reservation-retry/analysis.md):

> The completed pair is `results/proto-migration-access-reservation-retry-20261011-02/`.
> Both corrected guests pass. Each executes 48 trials / 672 entries: 48 parents,
> 48 closures, 96 ENROLL invocations, 96 hold releases, 144 continuation attempts
> (128 complete, sixteen missing-record refusals), 192 COPY attempts (48 migrations,
> 144 refusals) and 48 reads. Forty-eight first comparisons fail; 32 retry
> comparisons succeed and sixteen zero samples refuse before comparison. All 48
> parent, 48 competitor and 32 held publications succeed; none fails. Native/JIT
> match 96 cases, 1,632 snapshots and 192 reports. First extraction passes and
> checks every report, field, count, record, return and accepted-update sum.
> Diagnostic timeouts, recursion misses and unexpected execution errors are zero.
> Source returns remain distinct from TC return zero and test syscall success.

Recorded command/input/tool observations:

- `proto-migration-access-reservation-retry-20261011-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-access-reservation-retry-20261011-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-access-reservation-retry-20261011-02/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-access-reservation-retry-20261011-02/verify-reservation-retry.log.gz`: Verified archived executed sources, completed/failed attempt distinction, KVM commands, image identity, clean boot logs, exact transport change, CSV sizes and local links.
- `proto-migration-access-reservation-retry-20261011-02/commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-access-reservation-retry/summary.csv
- `proto-migration-access-reservation-retry-20261011-02/compiled/base-1-14-verifier.log.gz`: processed 2821 insns (limit 1000000) max_states_per_insn 31 total_states 181 peak_states 237 mark_read 0
- `proto-migration-access-reservation-retry-20261011-02/native/reports.csv.gz`: numeric.count_release_previous.min=0.0
- `proto-migration-access-reservation-retry-20261011-02/native/reports.csv.gz`: numeric.count_release_previous.max=0.0
- `proto-migration-access-reservation-retry-20261011-02/native/reports.csv.gz`: numeric.count_release_previous.sum=0.0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 363 regular files and read 240 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-access-reservation-retry-20261011-02/publication-bases.json.gz: scalar bases.docs/lessons/migration-claim-versus-ready.md too large for a key-data record
- proto-migration-access-reservation-retry-20261011-02/publication-bases.json.gz: scalar bases.docs/implementation.md too large for a key-data record
- proto-migration-access-reservation-retry-20261011-02/publication-bases.json.gz: scalar oldrow too large for a key-data record
- proto-migration-access-reservation-retry-20261011-02/publication-bases.json.gz: scalar newrow too large for a key-data record
- proto-migration-access-reservation-retry-20261011-02/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-reservation-retry-20261011-02/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-reservation-retry-20261011-02/compiled/base-1-9-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-reservation-retry-20261011-02/compiled/base-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

108 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-access-reservation-retry-20261011-02.tar.gz.001.csv](proto-migration-access-reservation-retry-20261011-02.tar.gz.001.csv), [proto-migration-access-reservation-retry-20261011-02.tar.gz.002.csv](proto-migration-access-reservation-retry-20261011-02.tar.gz.002.csv).
