# pp-argument-controls-20261016-03

Recorded 2026-10-10 from `results/pp-argument-controls-20261016-03`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/argument-analysis.md](../../archive/experiments/pp-process-versions/argument-analysis.md):

> In the final contract KVM guest, three harmless constant-return controls
> verify at8 processed instructions each. Both a single-member table and a
> mixed table with a valid first member refuse `EPROTOTYPE` for each control.
> The existing VMA policy completes1,024 correct calls after every refusal:
> 6,144 calls preserved. The controls are never invoked natively. The valid
> field-reading policy still verifies at18 instructions and publishes.
> Raw: `results/pp-argument-controls-20261016-03/`.

Recorded command/input/tool observations:

- `pp-argument-controls-20261016-03/contracts/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-argument-controls-20261016-03/contracts/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-argument-controls-20261016-03/contracts/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `pp-argument-controls-20261016-03/contracts-serial.log.gz`: RT_COMPONENT_RESULTS_BEGIN
- `pp-argument-controls-20261016-03/contracts-serial.log.gz`: RT_COMPONENT_RESULTS_END
- `pp-argument-controls-20261016-03/contracts-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1264881 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 44 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-argument-controls-20261016-03/contracts/manager-57.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-argument-controls-20261016-03/contracts/arguments.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-argument-controls-20261016-03/contracts/arguments.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [pp-argument-controls-20261016-03.001.csv](pp-argument-controls-20261016-03.001.csv).
