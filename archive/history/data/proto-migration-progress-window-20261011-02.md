# proto-migration-progress-window-20261011-02

Recorded 2026-10-10 from `results/proto-migration-progress-window-20261011-02`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-progress-window/README.md](../../../experiments/proto/archive/runtime/migration-progress-window/README.md):

> Analysis, summary, cases,
> states, maps, layouts,
> admission, attempts and
> extended lesson.
> Successful raw: `results/proto-migration-progress-window-20261011-02/`.
> Earlier raw: `results/proto-migration-progress-window-20261011-01/` contains
> a completed native run and one stock rejection: the hold passed a map
> pointer where `bpf_loop` requires a stack context. The corrected context
> contains the same map pointer in a stack record. Both attempts are retained,
> compressed and untracked. CSVs include that earlier native run and rejection.

Recorded command/input/tool observations:

- `proto-migration-progress-window-20261011-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-progress-window-20261011-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-progress-window-20261011-02/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-progress-window-20261011-02/README.md.gz`: `--rejected-run results/proto-migration-progress-window-20261011-01`.
- `proto-migration-progress-window-20261011-02/analysis.md.gz`: data race as an explanation of the mismatch. Atomicity of individual words
- `proto-migration-progress-window-20261011-02/publication-commit.log.gz`: {"argv": ["git", "commit", "--only", "-m", "proto: measure re-entry before migration progress publication", "--", "experiments/proto/archive/runtime/migration-progress-window/README.md", "experiments/proto/archive/runtime/migration-progress-window/abi.h", "experiments/proto/archive/runtime/migration-progress-window/admission.csv", "experiments/proto/archive/runtime/migration-progress-window/analysis.md", "experiments/proto/archive/runtime/migration-progress-window/attempts.csv", "experiments/proto/archive/runtime/migration-progress-window/cases.csv", "experiments/proto/archive/runtime/migration-progress-window/component.c", "experiments/proto/archive/runtime/migration-progress-window/control.cpp", "experiments/proto/archive/runtime/migration-progress-window/extract.py", "ex
- `proto-migration-progress-window-20261011-02/publication-commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-progress-window/summary.csv
- `proto-migration-progress-window-20261011-02/publication-staged-check.log.gz`: {"argv": ["git", "diff", "--cached", "--check", "--", "experiments/proto/archive/runtime/migration-progress-window/README.md", "experiments/proto/archive/runtime/migration-progress-window/abi.h", "experiments/proto/archive/runtime/migration-progress-window/admission.csv", "experiments/proto/archive/runtime/migration-progress-window/analysis.md", "experiments/proto/archive/runtime/migration-progress-window/attempts.csv", "experiments/proto/archive/runtime/migration-progress-window/cases.csv", "experiments/proto/archive/runtime/migration-progress-window/component.c", "experiments/proto/archive/runtime/migration-progress-window/control.cpp", "experiments/proto/archive/runtime/migration-progress-window/extract.py", "experiments/proto/archive/runtime/migration-progress-window/hold.h", "experime
- `proto-migration-progress-window-20261011-02/native/kernel.log.gz`: [    1.606316] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-migration-progress-window-20261011-02/native/kernel.log.gz`: [    1.620944] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-migration-progress-window-20261011-02/native/kernel.log.gz`: [    1.665917] control (106) used greatest stack depth: 13656 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 449 regular files and read 298 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-progress-window-20261011-02/publication-initial-bases.json.gz: scalar docs/implementation.md too large for a key-data record
- proto-migration-progress-window-20261011-02/publication-bases.json.gz: scalar todo_base too large for a key-data record
- proto-migration-progress-window-20261011-02/publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-progress-window/cases.csv too large for a key-data record
- proto-migration-progress-window-20261011-02/publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-progress-window/layouts.csv too large for a key-data record
- proto-migration-progress-window-20261011-02/publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-progress-window/maps.csv too large for a key-data record
- proto-migration-progress-window-20261011-02/publication-expected.json.gz: scalar experiments/proto/archive/runtime/migration-progress-window/stages.csv too large for a key-data record
- proto-migration-progress-window-20261011-02/publication-expected.json.gz: scalar docs/implementation.md too large for a key-data record
- proto-migration-progress-window-20261011-02/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

137 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-progress-window-20261011-02.001.csv](proto-migration-progress-window-20261011-02.001.csv), [proto-migration-progress-window-20261011-02.002.csv](proto-migration-progress-window-20261011-02.002.csv).
