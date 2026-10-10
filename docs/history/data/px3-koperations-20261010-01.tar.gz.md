# px3-koperations-20261010-01.tar.gz

Recorded 2026-10-10 from `results/px3-koperations-20261010-01.tar.gz`. Run date 2026-10-10 (name); lane PX3; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/koperation-instructions/README.md](../../../experiments/proto/koperation-instructions/README.md):

> Raw: `results/px3-koperations-20261010-01/` (`instruction.log.gz`,
> `linux-console.log.gz`, `build.log.gz`, `cycles.json`, `linux-summary.txt`).
> The Linux image is read directly from
> `.build/p-rdmsr-admission-20261009/arch/x86/boot/bzImage`; it is the existing
> Linux 7.1.8 test image with L1 descriptors, not the canonical image.

Recorded command/input/tool observations:

- `px3-koperations-20261010-01/linux-console.log.gz`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  9 22:08:25 UTC 2026
- `px3-koperations-20261010-01/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-koperations-20261010-01/linux-console.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `px3-koperations-20261010-01/linux-console.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `px3-koperations-20261010-01/linux-console.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `px3-koperations-20261010-01/linux-summary.txt`: PX3_TYPE case=percpu_delta_dereference admitted=0 errno=13 expected=0
- `px3-koperations-20261010-01/linux-summary.txt`: PX3_TYPING_DONE errors=0 executed=0
- `px3-koperations-20261010-01/linux-summary.txt`: PX3_EXIT=0

The extract contains 200 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px3-koperations-20261010-01.tar.gz.001.csv](px3-koperations-20261010-01.tar.gz.001.csv).
