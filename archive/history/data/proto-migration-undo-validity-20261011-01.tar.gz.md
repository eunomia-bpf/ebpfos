# proto-migration-undo-validity-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-migration-undo-validity-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-undo-validity/README.md](../../../experiments/proto/archive/runtime/migration-undo-validity/README.md):

> **What it teaches.** Ownership of an unfinished migration does not establish
> which undo values exist. A returning failure can precede the save itself.
> Recovery must preserve that distinction before reopening old-layout access.
> This tests explicit returning errors at three source boundaries, not a lost
> CPU, a dead owner, concurrent recovery or an automatically generated migrator.
> The lesson records
> the new undo-before-save trap.
>
> Raw: `results/proto-migration-undo-validity-20261011-01/`, compressed and retained.
>
> ```sh
> python3 experiments/proto/archive/runtime/migration-undo-validity/run.py --out results/NEW-RUN
> python3 experiments/proto/archive/runtime/migration-undo-validity/extract.py --run results/NEW-RUN
> ```

Recorded command/input/tool observations:

- `proto-migration-undo-validity-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-undo-validity-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-undo-validity-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-undo-validity-20261011-01/README.md.gz`: reads deferred, and all 96 deliberately failed prefixes returned 5.
- `proto-migration-undo-validity-20261011-01/compiled/cases.csv.gz`: numeric.failed_saved_counter.count=112
- `proto-migration-undo-validity-20261011-01/publication-commit.log.gz`: {"argv": ["git", "commit", "--only", "-m", "proto: measure undo validity after reserved migration errors", "--", "docs/implementation.md", "docs/lessons.md", "docs/lessons/migration-undo-value-validity.md", "experiments/proto/archive/runtime/migration-undo-validity/README.md", "experiments/proto/archive/runtime/migration-undo-validity/abi.h", "experiments/proto/archive/runtime/migration-undo-validity/admission.csv", "experiments/proto/archive/runtime/migration-undo-validity/analysis.md", "experiments/proto/archive/runtime/migration-undo-validity/attempts.csv", "experiments/proto/archive/runtime/migration-undo-validity/cases.csv", "experiments/proto/archive/runtime/migration-undo-validity/component.c", "experiments/proto/migration-undo-validit
- `proto-migration-undo-validity-20261011-01/publication-commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-undo-validity/summary.csv
- `proto-migration-undo-validity-20261011-01/README.md.gz`: # Undo after a reserved migration returns an error
- `proto-migration-undo-validity-20261011-01/analysis.md.gz`: returning error, 96 aborts, 80 applied undos and 16 skipped undos. Both report
- `proto-migration-undo-validity-20261011-01/analysis.md.gz`: function lengths agree with kernel queries. Stock verification processed
- `proto-migration-undo-validity-20261011-01/analysis.md.gz`: The error behavior is preserved equally by native code and the admitted JIT.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 736 regular files and read 490 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-undo-validity-20261011-01/publication-initial-bases.json.gz: scalar docs/implementation.md too large for a key-data record
- proto-migration-undo-validity-20261011-01/publication-initial-bases.json.gz: scalar docs/lessons.md too large for a key-data record
- proto-migration-undo-validity-20261011-01/publication-bases.json.gz: scalar base.docs/implementation.md too large for a key-data record
- proto-migration-undo-validity-20261011-01/publication-bases.json.gz: scalar base.docs/lessons.md too large for a key-data record
- proto-migration-undo-validity-20261011-01/compiled/base-5-11-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-undo-validity-20261011-01/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-undo-validity-20261011-01/compiled/base-5-4-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-undo-validity-20261011-01/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

235 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-undo-validity-20261011-01.tar.gz.001.csv](proto-migration-undo-validity-20261011-01.tar.gz.001.csv).
