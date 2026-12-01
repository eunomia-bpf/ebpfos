# proto-percpu-layout-population-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-percpu-layout-population-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/percpu-layout-population/README.md](../../../experiments/proto/archive/runtime/percpu-layout-population/README.md):

> Analysis, summary, cases,
> stages, CPU transitions, bindings,
> layouts, admission, attempts
> and lesson.
> Compressed raw: `results/proto-percpu-layout-population-20261011-01/`.
> The first build and both real KVM boots succeed; raw remains untracked.

Recorded command/input/tool observations:

- `proto-percpu-layout-population-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-percpu-layout-population-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-percpu-layout-population-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-percpu-layout-population-20261011-01/README.md.gz`: The stock-JIT guest uses a real per-CPU array map; admitted code migrates the
- `proto-percpu-layout-population-20261011-01/README.md.gz`: **Result.** All 16 online-only trials per guest leave CPU 3's counter short
- `proto-percpu-layout-population-20261011-01/README.md.gz`: [Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
- `proto-percpu-layout-population-20261011-01/analysis.md.gz`: and ten states. Each writer is 49 instructions / 232 JIT bytes, processed 33
- `proto-percpu-layout-population-20261011-01/analysis.md.gz`: instructions / two states; each reader is 41 / 201, processed 25 / two states.
- `proto-percpu-layout-population-20261011-01/analysis.md.gz`: compiler output, object BTF/IR, actual admitted bytecode/JIT, complete

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 483 regular files and read 321 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-percpu-layout-population-20261011-01/publication-todo-base.json.gz: scalar base too large for a key-data record
- proto-percpu-layout-population-20261011-01/publication-todo-base.json.gz: scalar expected too large for a key-data record
- proto-percpu-layout-population-20261011-01/compiled/r-1-11-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-layout-population-20261011-01/compiled/r-1-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-layout-population-20261011-01/compiled/r-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-layout-population-20261011-01/compiled/w-1-13-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-layout-population-20261011-01/compiled/w-1-2-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-layout-population-20261011-01/compiled/w-1-14-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

140 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-percpu-layout-population-20261011-01.tar.gz.001.csv](proto-percpu-layout-population-20261011-01.tar.gz.001.csv).
