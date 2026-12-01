# pp-export-after-20261016-01

Recorded 2026-10-10 from `results/pp-export-after-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/exports-analysis.md](../../archive/experiments/pp-process-versions/exports-analysis.md):

> | Offered table | Before | After |
> |---|---|---|
> | Policy first | 5 accept | 5 accept |
> | Policy after another export | 5 refuse EPROTOTYPE | 5 accept |
> | Policy missing | 5 refuse EPROTOTYPE | 5 refuse ENOENT |
> | Conflicting policy duplicates | 5 accept first | 5 refuse ENOTUNIQ |
>
> Raw: `results/pp-export-before-20261016-01/` and
> `results/pp-export-after-20261016-01/`.
>
> Two capability-free UID1000 BusyBox groups use three policy views containing
> two exports each. Their memory-policy slots are1,0,1. All views share one
> unchanged scheduler `to_ratio` graph, which verifies at14 processed instructions
> with two functions. This extra export exercises composition and graph lifetime;
> it is not invoked from these private views. It remains present while mappings
> retain a view and disappears from the stock BPF registry after final unmap.
> Lifetime.

Recorded command/input/tool observations:

- `pp-export-after-20261016-01/resolved/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-export-after-20261016-01/resolved/kernel.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `pp-export-after-20261016-01/resolved/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-export-after-20261016-01/resolved-serial.log.gz`: RT_COMPONENT_RESULTS_BEGIN
- `pp-export-after-20261016-01/resolved-serial.log.gz`: RT_COMPONENT_RESULTS_END
- `pp-export-after-20261016-01/resolved-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1343491 (timeout)
- `pp-export-after-20261016-01/resolved/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 34 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-export-after-20261016-01/resolved/exports.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-export-after-20261016-01/resolved/exports.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-export-after-20261016-01/resolved/manager-56.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [pp-export-after-20261016-01.001.csv](pp-export-after-20261016-01.001.csv).
