# proto-shared-state-layout-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-shared-state-layout-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/process-versions/shared-state-layout/README.md](../../../experiments/proto/archive/process-versions/shared-state-layout/README.md):

> Analysis, summary, cases,
> stages, bindings, layouts,
> admission, attempts and
> lesson.
> Compressed raw: `results/proto-shared-state-layout-20261011-01/`.
> The first build and both boots pass. No product, image, kernel or verifier
> change was made. Neither guest loads a native test module.

Recorded command/input/tool observations:

- `proto-shared-state-layout-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-shared-state-layout-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-shared-state-layout-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-shared-state-layout-20261011-01/publication-commit.log.gz`: [main 12fed2203] Measure state-layout mismatch behind a scalar replacement interface
- `proto-shared-state-layout-20261011-01/publication-commit.log.gz`: create mode 100644 experiments/proto/archive/process-versions/shared-state-layout/summary.csv
- `proto-shared-state-layout-20261011-01/compiled/3-5-verifier.log.gz`: processed 33 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `proto-shared-state-layout-20261011-01/native/kernel.log.gz`: [    0.613102] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-shared-state-layout-20261011-01/native/kernel.log.gz`: [    0.622612] busybox (70) used greatest stack depth: 13848 bytes left
- `proto-shared-state-layout-20261011-01/native/kernel.log.gz`: [    0.630694] busybox (72) used greatest stack depth: 13352 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 375 regular files and read 247 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-shared-state-layout-20261011-01/compiled/2-11-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-shared-state-layout-20261011-01/compiled/1-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-shared-state-layout-20261011-01/compiled/3-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-shared-state-layout-20261011-01/compiled/2-10-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-shared-state-layout-20261011-01/compiled/1-1-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-shared-state-layout-20261011-01/compiled/2-4-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-shared-state-layout-20261011-01/compiled/base-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-shared-state-layout-20261011-01/compiled/1-7-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

106 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-shared-state-layout-20261011-01.tar.gz.001.csv](proto-shared-state-layout-20261011-01.tar.gz.001.csv).
