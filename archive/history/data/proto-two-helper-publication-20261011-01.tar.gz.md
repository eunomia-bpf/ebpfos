# proto-two-helper-publication-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-two-helper-publication-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/two-helper-publication/README.md](../../../experiments/proto/archive/runtime/two-helper-publication/README.md):

> Analysis, summary CSV, per-call CSV,
> attachment CSV, admission CSV,
> attempts CSV and lesson.
> Raw: `results/proto-two-helper-publication-20261011-01/`, compressed.

Recorded command/input/tool observations:

- `proto-two-helper-publication-20261011-01/bpf-compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-two-helper-publication-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-two-helper-publication-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-two-helper-publication-20261011-01/commit.log.gz`: [main 860672d4f] proto: measure failed publication across two compiled helpers
- `proto-two-helper-publication-20261011-01/native-disassembly.log.gz`: 254: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-two-helper-publication-20261011-01/commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/two-helper-publication/summary.csv
- `proto-two-helper-publication-20261011-01/native/kernel.log.gz`: [    1.622107] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-two-helper-publication-20261011-01/native/kernel.log.gz`: [    1.626005] busybox (69) used greatest stack depth: 13808 bytes left
- `proto-two-helper-publication-20261011-01/native/kernel.log.gz`: [    1.722450] busybox (73) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 658 regular files and read 431 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-two-helper-publication-20261011-01/compiled/b-1-10-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-two-helper-publication-20261011-01/compiled/b-1-4-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-two-helper-publication-20261011-01/compiled/a-0-5-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-two-helper-publication-20261011-01/compiled/b-1-3-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-two-helper-publication-20261011-01/compiled/b-1-10-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-two-helper-publication-20261011-01/compiled/incumbent-1-2-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-two-helper-publication-20261011-01/compiled/incumbent-0-12-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-two-helper-publication-20261011-01/compiled/incumbent-1-10-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

196 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-two-helper-publication-20261011-01.tar.gz.001.csv](proto-two-helper-publication-20261011-01.tar.gz.001.csv).
