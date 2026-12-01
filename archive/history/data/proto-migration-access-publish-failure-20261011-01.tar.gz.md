# proto-migration-access-publish-failure-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-migration-access-publish-failure-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-access-publish-failure/README.md](../../../experiments/proto/archive/runtime/migration-access-publish-failure/README.md):

> Analysis, cases, events,
> summary, admission, attempts,
> maps, layouts and the
> extended lesson.
> Compressed evidence remains under
> `results/proto-migration-access-publish-failure-20261011-01/`.

Recorded command/input/tool observations:

- `proto-migration-access-publish-failure-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-access-publish-failure-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-access-publish-failure-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-access-publish-failure-20261011-01/first-extraction.log.gz`: 96 trials / 640 entries match; per guest 32 real map publications fail -7, 16 missing cleanups leave access count after all registered work completes, and 16 own-reservation cleanups preserve existing work and allow copying; 48 loads admit.
- `proto-migration-access-publish-failure-20261011-01/commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-access-publish-failure/summary.csv
- `proto-migration-access-publish-failure-20261011-01/prepublication-status.log.gz`: M tools/componentizer/idioms/finite_symbol_results.h
- `proto-migration-access-publish-failure-20261011-01/prepublication-status.log.gz`: M tools/componentizer/idioms/test_finite_symbol_results.py
- `proto-migration-access-publish-failure-20261011-01/native/kernel.log.gz`: [    1.483386] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-migration-access-publish-failure-20261011-01/native/kernel.log.gz`: [    1.497092] busybox (70) used greatest stack depth: 13728 bytes left
- `proto-migration-access-publish-failure-20261011-01/native/kernel.log.gz`: [    1.535055] control (75) used greatest stack depth: 13616 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 350 regular files and read 232 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-access-publish-failure-20261011-01/publication-bases.json.gz: scalar bases.docs/lessons/migration-claim-versus-ready.md too large for a key-data record
- proto-migration-access-publish-failure-20261011-01/publication-bases.json.gz: scalar bases.docs/implementation.md too large for a key-data record
- proto-migration-access-publish-failure-20261011-01/publication-bases.json.gz: scalar oldrow too large for a key-data record
- proto-migration-access-publish-failure-20261011-01/publication-bases.json.gz: scalar newrow too large for a key-data record
- proto-migration-access-publish-failure-20261011-01/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-publish-failure-20261011-01/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-publish-failure-20261011-01/compiled/base-1-9-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-publish-failure-20261011-01/compiled/base-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

106 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-access-publish-failure-20261011-01.tar.gz.001.csv](proto-migration-access-publish-failure-20261011-01.tar.gz.001.csv).
