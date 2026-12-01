# proto-migration-prefix-reentry-20261011-02.tar.gz

Recorded 2026-10-10 from `results/proto-migration-prefix-reentry-20261011-02.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-prefix-reentry/README.md](../../../experiments/proto/archive/runtime/migration-prefix-reentry/README.md):

> Analysis, summary, cases,
> states, maps, layouts,
> admission, attempts and
> extended lesson.
> Compressed raw: `results/proto-migration-prefix-reentry-20261011-02/`.
> The preceding attempt, `results/proto-migration-prefix-reentry-20261011-01/`,
> failed to build because a helper header was outside the include path; no
> guest ran. Both attempts' compressed evidence is retained and untracked.

Recorded command/input/tool observations:

- `proto-migration-prefix-reentry-20261011-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-prefix-reentry-20261011-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-prefix-reentry-20261011-02/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-prefix-reentry-20261011-02/README.md.gz`: failed to build because a helper header was outside the include path; no
- `proto-migration-prefix-reentry-20261011-02/README.md.gz`: The published extract also records the failed attempt through
- `proto-migration-prefix-reentry-20261011-02/publication-commit.log.gz`: {"argv": ["git", "commit", "--only", "-m", "proto: measure split migration prefix re-entry", "--", "experiments/proto/archive/runtime/migration-prefix-reentry/README.md", "experiments/proto/archive/runtime/migration-prefix-reentry/abi.h", "experiments/proto/archive/runtime/migration-prefix-reentry/admission.csv", "experiments/proto/archive/runtime/migration-prefix-reentry/analysis.md", "experiments/proto/archive/runtime/migration-prefix-reentry/attempts.csv", "experiments/proto/archive/runtime/migration-prefix-reentry/cases.csv", "experiments/proto/archive/runtime/migration-prefix-reentry/component.c", "experiments/proto/archive/runtime/migration-prefix-reentry/control.cpp", "experiments/proto/archive/runtime/migration-prefix-reentry/extract.py", "experiments/proto/migratio
- `proto-migration-prefix-reentry-20261011-02/publication-commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-prefix-reentry/summary.csv
- `proto-migration-prefix-reentry-20261011-02/publication-staged-check.log.gz`: {"argv": ["git", "diff", "--cached", "--check", "--", "experiments/proto/archive/runtime/migration-prefix-reentry/README.md", "experiments/proto/archive/runtime/migration-prefix-reentry/abi.h", "experiments/proto/archive/runtime/migration-prefix-reentry/admission.csv", "experiments/proto/archive/runtime/migration-prefix-reentry/analysis.md", "experiments/proto/archive/runtime/migration-prefix-reentry/attempts.csv", "experiments/proto/archive/runtime/migration-prefix-reentry/cases.csv", "experiments/proto/archive/runtime/migration-prefix-reentry/component.c", "experiments/proto/archive/runtime/migration-prefix-reentry/control.cpp", "experiments/proto/archive/runtime/migration-prefix-reentry/extract.py", "experiments/proto/archive/runtime/migration-prefix-reentry/layouts.csv", "experiments/p
- `proto-migration-prefix-reentry-20261011-02/analysis.md.gz`: # Result and measured scope
- `proto-migration-prefix-reentry-20261011-02/analysis.md.gz`: operations use the stock verifier/JIT. All 64 admitted copies have 162 BPF
- `proto-migration-prefix-reentry-20261011-02/analysis.md.gz`: Attempt `results/proto-migration-prefix-reentry-20261011-01/` failed during

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 448 regular files and read 298 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-prefix-reentry-20261011-02/publication-bases.json.gz: scalar todo_base too large for a key-data record
- proto-migration-prefix-reentry-20261011-02/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-prefix-reentry-20261011-02/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-prefix-reentry-20261011-02/compiled/base-1-9-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-prefix-reentry-20261011-02/compiled/base-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-prefix-reentry-20261011-02/compiled/base-3-7-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-prefix-reentry-20261011-02/compiled/base-0-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-prefix-reentry-20261011-02/compiled/base-3-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

135 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-prefix-reentry-20261011-02.tar.gz.001.csv](proto-migration-prefix-reentry-20261011-02.tar.gz.001.csv), [proto-migration-prefix-reentry-20261011-02.tar.gz.002.csv](proto-migration-prefix-reentry-20261011-02.tar.gz.002.csv).
