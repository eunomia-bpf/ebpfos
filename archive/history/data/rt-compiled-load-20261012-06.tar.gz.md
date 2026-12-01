# rt-compiled-load-20261012-06.tar.gz

Recorded 2026-10-10 from `results/rt-compiled-load-20261012-06.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/load-analysis.md](../../archive/experiments/rt-component-runtime/load-analysis.md):

> Run 04 and
> run 05 complete native loads and
> 128 source calls but falsely count seven descriptor failures. The info-query
> API reports EBADFD for these closed references, rather than the test's assumed
> EBADF. Run 06 retains that exact
> diagnostic. The corrected test uses `fcntl(F_GETFD)`, whose EBADF result tests
> descriptor lifetime directly. Failed observations are not relabeled as passes.

Recorded command/input/tool observations:

- `rt-compiled-load-20261012-06/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026
- `rt-compiled-load-20261012-06/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-compiled-load-20261012-06/compiled/control.log.gz`: load trial 0 failed -14
- `rt-compiled-load-20261012-06/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-compiled-load-20261012-06/compiled/loader-verifier.log.gz`: stack depth 184+0
- `rt-compiled-load-20261012-06/compiled/loader-verifier.log.gz`: processed 91 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0
- `rt-compiled-load-20261012-06/native/loaded-5-verifier.log.gz`: processed 609 insns (limit 1000000) max_states_per_insn 3 total_states 55 peak_states 55 mark_read 0
- `rt-compiled-load-20261012-06/native/loaded-4-verifier.log.gz`: stack depth 32+0+0
- `rt-compiled-load-20261012-06/native/loaded-4-verifier.log.gz`: processed 609 insns (limit 1000000) max_states_per_insn 3 total_states 55 peak_states 55 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 52 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-compiled-load-20261012-06/compiled/loader-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-06/compiled/loaded.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-06/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-06/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-06/native/loaded.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-06/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-06/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-06/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-compiled-load-20261012-06.tar.gz.001.csv](rt-compiled-load-20261012-06.tar.gz.001.csv).
