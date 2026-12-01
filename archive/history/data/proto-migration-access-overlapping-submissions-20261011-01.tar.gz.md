# proto-migration-access-overlapping-submissions-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-migration-access-overlapping-submissions-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-access-overlapping-submissions/README.md](../../../experiments/proto/archive/runtime/migration-access-overlapping-submissions/README.md):

> Analysis, cases, stages,
> reports, summary, attempts,
> admission, maps, layouts and the
> extended lesson.
> Compressed raw remains under
> `results/proto-migration-access-overlapping-submissions-20261011-01/`.

Recorded command/input/tool observations:

- `proto-migration-access-overlapping-submissions-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-access-overlapping-submissions-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-access-overlapping-submissions-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-access-overlapping-submissions-20261011-01/first-extraction.log.gz`: 96 trials / 1440 snapshots / 192 reports / 1152 actual entries match; all 48 overlapping second submissions per guest publish and all 48 held first publications really fail -7; all 16 shared-word cases lose cleanup ownership and retain phantom work, while all 16 separate-word cases and 16 cleanup-before-other-completion controls release access and preserve updates; 48 stock loads admit.
- `proto-migration-access-overlapping-submissions-20261011-01/publication-scope-failure.json.gz`: failing_path=docs/implementation.md
- `proto-migration-access-overlapping-submissions-20261011-01/prepublication-status.log.gz`: M tools/componentizer/static_calls/pass.cpp
- `proto-migration-access-overlapping-submissions-20261011-01/commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-access-overlapping-submissions/summary.csv
- `proto-migration-access-overlapping-submissions-20261011-01/native/reports.csv.gz`: numeric.count_release_previous.min=0.0
- `proto-migration-access-overlapping-submissions-20261011-01/native/reports.csv.gz`: numeric.count_release_previous.max=5.0
- `proto-migration-access-overlapping-submissions-20261011-01/native/reports.csv.gz`: numeric.count_release_previous.sum=80.0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 362 regular files and read 241 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-access-overlapping-submissions-20261011-01/initial-publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-access-overlapping-submissions/cases.csv too large for a key-data record
- proto-migration-access-overlapping-submissions-20261011-01/initial-publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-access-overlapping-submissions/maps.csv too large for a key-data record
- proto-migration-access-overlapping-submissions-20261011-01/initial-publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-access-overlapping-submissions/reports.csv too large for a key-data record
- proto-migration-access-overlapping-submissions-20261011-01/initial-publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-access-overlapping-submissions/stages.csv too large for a key-data record
- proto-migration-access-overlapping-submissions-20261011-01/initial-publication-expected.json.gz: scalar docs/lessons/migration-claim-versus-ready.md too large for a key-data record
- proto-migration-access-overlapping-submissions-20261011-01/initial-publication-expected.json.gz: scalar docs/implementation.md too large for a key-data record
- proto-migration-access-overlapping-submissions-20261011-01/publication-bases.json.gz: scalar bases.docs/lessons/migration-claim-versus-ready.md too large for a key-data record
- proto-migration-access-overlapping-submissions-20261011-01/publication-bases.json.gz: scalar bases.docs/implementation.md too large for a key-data record

118 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-access-overlapping-submissions-20261011-01.tar.gz.001.csv](proto-migration-access-overlapping-submissions-20261011-01.tar.gz.001.csv), [proto-migration-access-overlapping-submissions-20261011-01.tar.gz.002.csv](proto-migration-access-overlapping-submissions-20261011-01.tar.gz.002.csv).
