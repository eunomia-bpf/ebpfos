# rt-random-filter-contexts-20261015-01

Recorded 2026-10-10 from `results/rt-random-filter-contexts-20261015-01`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/random-link-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/random-link-analysis.md):

> - `results/rt-random-native-image-20261015-01/`: initial native registration link.
> - `results/rt-busybox-random-link-20261015-01/`: complete native workload and real compiled load refusal; no replacement credit.
> - `results/rt-random-native-registry-20261015-01/`: KVM registration readback.
> - `results/rt-random-filter-diagnostic-20261015-01/` and `-02/`: exact context and rejecting-filter diagnostics, with temporary sources.
> - `results/rt-random-native-image-20261015-02/`: repaired scoped link, retained images/native objects and round-trip archive readback.
> - `results/rt-busybox-random-link-20261015-02/`: final native/compiled pair, source and compiler snapshots, failed initial report and final extraction.
> - `results/rt-random-link-regression-20261015-01/`: fresh preceding native/compiled pair on the repaired image.
> - `results/rt-random-filter-contexts-20261015-01/` and `-02/`: initial and corrected context controls; only the second receives template-check credit.

Recorded command/input/tool observations:

- `rt-random-filter-contexts-20261015-01/controls/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-random-filter-contexts-20261015-01/controls/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-random-filter-contexts-20261015-01/controls/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-random-filter-contexts-20261015-01/controls-serial.log.gz`: PROTO_RESULTS_BEGIN
- `rt-random-filter-contexts-20261015-01/controls-serial.log.gz`: PROTO_RESULTS_END
- `rt-random-filter-contexts-20261015-01/controls-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2778800 (timeout)
- `rt-random-filter-contexts-20261015-01/controls/add8-unmarked_raw.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-random-filter-contexts-20261015-01/controls/regstore8-syscall.log.gz`: processed 1 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-random-filter-contexts-20261015-01/controls/store8-ordinary_observer.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 29 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-random-filter-contexts-20261015-01/controls/contexts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-random-filter-contexts-20261015-01.001.csv](rt-random-filter-contexts-20261015-01.001.csv).
