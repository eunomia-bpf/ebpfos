# proto-layout-user-publication-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-layout-user-publication-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/layout-user-publication/README.md](../../../experiments/proto/archive/native-abi/layout-user-publication/README.md):

> Analysis, summary, cases,
> stages, bindings, layouts,
> admission, attempts and
> existing lesson.
> Compressed raw: `results/proto-layout-user-publication-20261011-01/`.
> The first build and both boots succeed. No product, image, kernel or verifier
> change was made; neither guest loads a test module.

Recorded command/input/tool observations:

- `proto-layout-user-publication-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-layout-user-publication-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-layout-user-publication-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-layout-user-publication-20261011-01/publication-commit.log.gz`: create mode 100644 experiments/proto/archive/native-abi/layout-user-publication/summary.csv
- `proto-layout-user-publication-20261011-01/compiled/w-3-8-verifier.log.gz`: processed 33 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `proto-layout-user-publication-20261011-01/compiled/w-3-11-verifier.log.gz`: processed 33 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `proto-layout-user-publication-20261011-01/native/kernel.log.gz`: [    1.540749] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-layout-user-publication-20261011-01/native/kernel.log.gz`: [    1.555716] busybox (67) used greatest stack depth: 13848 bytes left
- `proto-layout-user-publication-20261011-01/native/kernel.log.gz`: [    1.584454] busybox (69) used greatest stack depth: 13352 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 662 regular files and read 437 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-layout-user-publication-20261011-01/compiled/r-1-11-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-layout-user-publication-20261011-01/compiled/w-3-3-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-layout-user-publication-20261011-01/compiled/r-1-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-layout-user-publication-20261011-01/compiled/r-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-layout-user-publication-20261011-01/compiled/r-3-10-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-layout-user-publication-20261011-01/compiled/w-1-13-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-layout-user-publication-20261011-01/compiled/w-1-2-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-layout-user-publication-20261011-01/compiled/r-3-8-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

200 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-layout-user-publication-20261011-01.tar.gz.001.csv](proto-layout-user-publication-20261011-01.tar.gz.001.csv), [proto-layout-user-publication-20261011-01.tar.gz.002.csv](proto-layout-user-publication-20261011-01.tar.gz.002.csv).
