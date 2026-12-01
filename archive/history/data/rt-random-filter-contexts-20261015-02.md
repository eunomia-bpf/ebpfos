# rt-random-filter-contexts-20261015-02

Recorded 2026-10-10 from `results/rt-random-filter-contexts-20261015-02`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/random-link-README.md](../../archive/experiments/rt-component-runtime/native-entry/random-link-README.md):

> Run a scoped native L1 relink with `build_native_boundary_image.py --build PATH
> --out results/RUN`, then `run.py --busybox-random-link --kernel-build PATH/image-final
> --source-group results/rt-busybox-vma-20261014-04/source.bc.gz --context-tool TOOL
> --out results/RUN`. Run the preceding `--busybox-pending-effects` mode separately
> on the same image, then use `extract_random_link.py --run results/RUN --regression
> results/PRECEDING --contexts results/rt-random-filter-contexts-20261015-02 --out random-link-data`. The supplied context tool is the
> retained source-component context linker, not a verifier or interpreter.

Recorded command/input/tool observations:

- `rt-random-filter-contexts-20261015-02/controls/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-random-filter-contexts-20261015-02/controls/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-random-filter-contexts-20261015-02/controls/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-random-filter-contexts-20261015-02/controls-serial.log.gz`: PROTO_RESULTS_BEGIN
- `rt-random-filter-contexts-20261015-02/controls-serial.log.gz`: PROTO_RESULTS_END
- `rt-random-filter-contexts-20261015-02/controls-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2779690 (timeout)
- `rt-random-filter-contexts-20261015-02/controls/add8-unmarked_raw.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-random-filter-contexts-20261015-02/controls/regstore8-syscall.log.gz`: processed 3 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-random-filter-contexts-20261015-02/controls/store8-ordinary_observer.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-random-filter-contexts-20261015-02/controls/contexts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-random-filter-contexts-20261015-02.001.csv](rt-random-filter-contexts-20261015-02.001.csv).
