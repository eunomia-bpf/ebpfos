# pp-concurrent-20261016-01

Recorded 2026-10-10 from `results/pp-concurrent-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/concurrent-analysis.md](../../archive/experiments/pp-process-versions/concurrent-analysis.md):

> Raw execution, worker source/binary, commands, verifier/JIT output and guest
> logs: `results/pp-concurrent-20261016-01/`. Exact reused image:
> `results/pp-rebind-image-20261016-01/bzImage.gz`; reused RT binaries and source
> snapshots: `results/pp-rebind-20261016-01/`. Identity remains Linux 7.1.8 #6,
> Clang/LLD18.1.3, CONFIG_NET=n, older pair-entry API and historical
> 2,048-subprogram cap. Policy graphs use two functions, verifying at 6/8
> instructions; this does not establish pristine upstream-budget admission.
> There is no whole-image batch or verifier/budget change. Native attachment
> and rebinding remain a diagnostic carrier; RT publication and policy bodies
> are verified eBPF, while page-cache/COW algorithms remain native Linux.
> General direct-call routing and integration into RT's full current workload
> remain open.

Recorded command/input/tool observations:

- `pp-concurrent-20261016-01/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `pp-concurrent-20261016-01/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-concurrent-20261016-01/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-concurrent-20261016-01/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `pp-concurrent-20261016-01/native-serial.log.gz`: RT_COMPONENT_RESULTS_BEGIN
- `pp-concurrent-20261016-01/native-serial.log.gz`: RT_COMPONENT_RESULTS_END
- `pp-concurrent-20261016-01/native-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 912424 (timeout)
- `pp-concurrent-20261016-01/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-concurrent-20261016-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 98 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-concurrent-20261016-01/compiled/rebind.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-concurrent-20261016-01/compiled/rebind.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-concurrent-20261016-01/compiled/manager-57.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-concurrent-20261016-01/compiled/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-concurrent-20261016-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-concurrent-20261016-01/compiled/shared.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-concurrent-20261016-01/compiled/shared.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-concurrent-20261016-01/compiled/file-cases.csv.gz: some rows disagree with the table header; the CSV records the extent

22 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-concurrent-20261016-01.001.csv](pp-concurrent-20261016-01.001.csv).
