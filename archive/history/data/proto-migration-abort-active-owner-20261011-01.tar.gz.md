# proto-migration-abort-active-owner-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-migration-abort-active-owner-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-abort-active-owner/README.md](../../../experiments/proto/archive/runtime/migration-abort-active-owner/README.md):

> Analysis, summary, cases,
> states, actor reports, admission,
> attempts and extended recovery lesson.
> Raw: `results/proto-migration-abort-active-owner-20261011-01/`, compressed and retained.

Recorded command/input/tool observations:

- `proto-migration-abort-active-owner-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-abort-active-owner-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-abort-active-owner-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-abort-active-owner-20261011-01/extraction-initial.log.gz`: AssertionError: ({'mode': 'native', 'policy': 'abort_while_held', 'trial': '0', 'phase': 'initialized', 'word0': '100', 'word1': '1000', 'sum': '0', 'calls': '0', 'version': '0', 'saved_counter': '0', 'saved_valid': '0', 'progress_phase': '0', 'reached': '0', 'release': '0', 'done': '0', 'timeouts': '0', 'caller_done': '1'}, {'mode': 'native', 'policy': 'abort_while_held', 'trial': 0, 'phase': 'initialized', 'word0': 100, 'word1': 1000, 'sum': 0, 'calls': 0, 'version': 0, 'saved_counter': 0, 'saved_valid': 0, 'progress_phase': 0, 'reached': 0, 'release': 0, 'done': 0, 'timeouts': 0, 'caller_done': 0})
- `proto-migration-abort-active-owner-20261011-01/component-btf.log.gz`: 'prefix_failures' type_id=12 bits_offset=576
- `proto-migration-abort-active-owner-20261011-01/publication-commit.log.gz`: {"argv": ["git", "commit", "--only", "-m", "proto: measure undo while a reserved migrator remains active", "--", "docs/implementation.md", "docs/lessons/migration-undo-value-validity.md", "experiments/proto/archive/runtime/migration-abort-active-owner/README.md", "experiments/proto/archive/runtime/migration-abort-active-owner/abi.h", "experiments/proto/archive/runtime/migration-abort-active-owner/admission.csv", "experiments/proto/archive/runtime/migration-abort-active-owner/analysis.md", "experiments/proto/archive/runtime/migration-abort-active-owner/attempts.csv", "experiments/proto/archive/runtime/migration-abort-active-owner/cases.csv", "experiments/proto/archive/runtime/migration-abort-active-owner/component.c", "experiments/proto/migrat
- `proto-migration-abort-active-owner-20261011-01/publication-commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-abort-active-owner/summary.csv
- `proto-migration-abort-active-owner-20261011-01/analysis.md.gz`: and recursion misses. All [48 loads](admission.csv) admitted: 252 loaded BPF
- `proto-migration-abort-active-owner-20261011-01/analysis.md.gz`: instructions, 1,485 JIT bytes in two functions, 1,593 processed verifier
- `proto-migration-abort-active-owner-20261011-01/analysis.md.gz`: remain open. The explicit diagnostic hold and fixture error establish no

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 359 regular files and read 239 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-abort-active-owner-20261011-01/publication-initial-bases.json.gz: scalar docs/implementation.md too large for a key-data record
- proto-migration-abort-active-owner-20261011-01/publication-bases.json.gz: scalar base.docs/implementation.md too large for a key-data record
- proto-migration-abort-active-owner-20261011-01/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-abort-active-owner-20261011-01/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-abort-active-owner-20261011-01/compiled/base-1-9-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-abort-active-owner-20261011-01/compiled/base-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-abort-active-owner-20261011-01/compiled/base-0-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-abort-active-owner-20261011-01/compiled/base-0-8-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

104 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-abort-active-owner-20261011-01.tar.gz.001.csv](proto-migration-abort-active-owner-20261011-01.tar.gz.001.csv), [proto-migration-abort-active-owner-20261011-01.tar.gz.002.csv](proto-migration-abort-active-owner-20261011-01.tar.gz.002.csv).
