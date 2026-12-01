# pp-rt-combined-20261016-05

Recorded 2026-10-10 from `results/pp-rt-combined-20261016-05`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/rt-analysis.md](../../archive/experiments/pp-process-versions/rt-analysis.md):

> Raw final execution is `results/pp-rt-combined-20261016-05/`. Earlier complete
> paired runs `-03/` and `-04/` use fresh instances of the same combined manager
> for publication; `-05/` uses the actual live instance. Module regressions are
> `results/pp-rt-regression-20261016-{01,02}/`, with `-02/` covering the final client.
> Focused native image construction and
> its failures are `results/pp-rt-image-20261016-{01,02,03,04}/`; runtime build /
> setup failures are `results/pp-rt-combined-20261016-{01,02}/`.
> All attempts, outcomes,
> phases, entry journal,
> manager programs, requests,
> lifetime, default compatibility
> and regression are extracted by `rt_report.py`.

Recorded command/input/tool observations:

- `pp-rt-combined-20261016-05/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `pp-rt-combined-20261016-05/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-rt-combined-20261016-05/compiled/kernel.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `pp-rt-combined-20261016-05/native/kernel.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `pp-rt-combined-20261016-05/previous-function_entries.bpf.c.log.gz`: int result=-22,state=-1,recovery=0;
- `pp-rt-combined-20261016-05/previous-function_entries.bpf.c.log.gz`: if(resident>=0)result=-16;
- `pp-rt-combined-20261016-05/previous-function_entries.bpf.c.log.gz`: result=bpf_ebpfos_function_entries_open_many(r->entries,count*sizeof(r->entries[0]));
- `pp-rt-combined-20261016-05/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-rt-combined-20261016-05/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 98 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-rt-combined-20261016-05/compiled/manager-55.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-combined-20261016-05/compiled/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-rt-combined-20261016-05/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-combined-20261016-05/compiled/shared.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-rt-combined-20261016-05/compiled/shared.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-combined-20261016-05/compiled/rt-source-exports.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-combined-20261016-05/compiled/costs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-rt-combined-20261016-05/native/cases.csv.gz: some rows disagree with the table header; the CSV records the extent

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-rt-combined-20261016-05.001.csv](pp-rt-combined-20261016-05.001.csv).
