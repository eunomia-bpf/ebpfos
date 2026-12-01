# proto-migration-key-reuse-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-migration-key-reuse-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-key-reuse/README.md](../../../experiments/proto/archive/runtime/migration-key-reuse/README.md):

> Analysis, summary, cases,
> stages, maps, layouts,
> admission, attempts and
> lesson.
> Compressed raw: `results/proto-migration-key-reuse-20261011-01/`.
> The first build and both KVM boots succeed. All expected insertion errors
> remain in the extract; raw stays untracked and compressed.

Recorded command/input/tool observations:

- `proto-migration-key-reuse-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-key-reuse-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-key-reuse-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-key-reuse-20261011-01/analysis.md.gz`: Linux's hash-map implementation. Neither source path conceals an error:
- `proto-migration-key-reuse-20261011-01/analysis.md.gz`: the insertion-failed stage and case retain -7 before recovery resets the
- `proto-migration-key-reuse-20261011-01/README.md.gz`: identity comparison, and delaying reuse until undo finishes. Stock admitted
- `proto-migration-key-reuse-20261011-01/README.md.gz`: **Result.** Undo by key alone swaps the new record's fields in all 16 trials
- `proto-migration-key-reuse-20261011-01/README.md.gz`: [Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
- `proto-migration-key-reuse-20261011-01/analysis.md.gz`: each has 176 BPF instructions / 815 JIT bytes / one function, processed 204
- `proto-migration-key-reuse-20261011-01/analysis.md.gz`: The first build and both boots complete with controller exit 0; no failed
- `proto-migration-key-reuse-20261011-01/analysis.md.gz`: build, timeout or rejected load preceded them. Raw remains retained.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 447 regular files and read 297 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-key-reuse-20261011-01/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-key-reuse-20261011-01/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-key-reuse-20261011-01/compiled/base-1-9-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-key-reuse-20261011-01/compiled/base-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-key-reuse-20261011-01/compiled/base-3-7-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-key-reuse-20261011-01/compiled/base-0-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-key-reuse-20261011-01/compiled/base-3-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-key-reuse-20261011-01/compiled/base-0-8-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

137 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-key-reuse-20261011-01.tar.gz.001.csv](proto-migration-key-reuse-20261011-01.tar.gz.001.csv).
