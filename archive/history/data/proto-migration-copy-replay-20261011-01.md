# proto-migration-copy-replay-20261011-01

Recorded 2026-10-10 from `results/proto-migration-copy-replay-20261011-01`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-copy-replay/README.md](../../../experiments/proto/archive/runtime/migration-copy-replay/README.md):

> Analysis, summary, cases,
> states, maps, layouts,
> admission, attempts and
> lesson.
> Compressed raw: `results/proto-migration-copy-replay-20261011-01/`.
> The first build and both real KVM boots succeed. All compressed primary
> evidence is retained and untracked.

Recorded command/input/tool observations:

- `proto-migration-copy-replay-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-copy-replay-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-copy-replay-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-copy-replay-20261011-01/analysis.md.gz`: no failed attempt or rejected load precedes them. No guest module or native
- `proto-migration-copy-replay-20261011-01/publication-commit.log.gz`: {"argv": ["git", "commit", "--only", "-m", "proto: measure completed migration copy replay", "--", "experiments/proto/archive/runtime/migration-copy-replay/README.md", "experiments/proto/archive/runtime/migration-copy-replay/abi.h", "experiments/proto/archive/runtime/migration-copy-replay/admission.csv", "experiments/proto/archive/runtime/migration-copy-replay/analysis.md", "experiments/proto/archive/runtime/migration-copy-replay/attempts.csv", "experiments/proto/archive/runtime/migration-copy-replay/cases.csv", "experiments/proto/archive/runtime/migration-copy-replay/component.c", "experiments/proto/archive/runtime/migration-copy-replay/control.cpp", "experiments/proto/archive/runtime/migration-copy-replay/extract.py", "experiments/proto/archive/runtime/migration-copy-replay/layouts.csv",
- `proto-migration-copy-replay-20261011-01/publication-commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-copy-replay/summary.csv
- `proto-migration-copy-replay-20261011-01/publication-staged-check.log.gz`: {"argv": ["git", "diff", "--cached", "--check", "--", "experiments/proto/archive/runtime/migration-copy-replay/README.md", "experiments/proto/archive/runtime/migration-copy-replay/abi.h", "experiments/proto/archive/runtime/migration-copy-replay/admission.csv", "experiments/proto/archive/runtime/migration-copy-replay/analysis.md", "experiments/proto/archive/runtime/migration-copy-replay/attempts.csv", "experiments/proto/archive/runtime/migration-copy-replay/cases.csv", "experiments/proto/archive/runtime/migration-copy-replay/component.c", "experiments/proto/archive/runtime/migration-copy-replay/control.cpp", "experiments/proto/archive/runtime/migration-copy-replay/extract.py", "experiments/proto/archive/runtime/migration-copy-replay/layouts.csv", "experiments/proto/archive/runtime/migration-copy-replay/map
- `proto-migration-copy-replay-20261011-01/native/kernel.log.gz`: [    1.491815] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-migration-copy-replay-20261011-01/native/kernel.log.gz`: [    1.506142] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-migration-copy-replay-20261011-01/native/kernel.log.gz`: [    1.601452] control (73) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 447 regular files and read 297 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-copy-replay-20261011-01/publication-bases.json.gz: scalar index_base too large for a key-data record
- proto-migration-copy-replay-20261011-01/publication-bases.json.gz: scalar todo_base too large for a key-data record
- proto-migration-copy-replay-20261011-01/publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-copy-replay/cases.csv too large for a key-data record
- proto-migration-copy-replay-20261011-01/publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-copy-replay/layouts.csv too large for a key-data record
- proto-migration-copy-replay-20261011-01/publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-copy-replay/stages.csv too large for a key-data record
- proto-migration-copy-replay-20261011-01/publication-expected.json.gz: scalar docs/implementation.md too large for a key-data record
- proto-migration-copy-replay-20261011-01/publication-expected.json.gz: scalar docs/lessons.md too large for a key-data record
- proto-migration-copy-replay-20261011-01/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

137 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-copy-replay-20261011-01.001.csv](proto-migration-copy-replay-20261011-01.001.csv), [proto-migration-copy-replay-20261011-01.002.csv](proto-migration-copy-replay-20261011-01.002.csv).
