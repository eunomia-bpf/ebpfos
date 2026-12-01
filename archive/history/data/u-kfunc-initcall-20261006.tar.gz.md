# u-kfunc-initcall-20261006.tar.gz

Recorded 2026-10-10 from `results/u-kfunc-initcall-20261006.tar.gz`. Run date 2026-10-06 (name); workstream U; stored allocation 24,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/REGISTRATION-COMMON.md](../../archive/experiments/u-imports/REGISTRATION-COMMON.md):

> Raw guest loads, verifier logs, composition transcript and per-root report are
> in `results/u-tagged-fixed-20261006.tar.gz` and
> `results/u-common-registration-20261006.tar.gz`; the boot trace and ID
> diagnosis are in `results/u-kfunc-initcall-20261006.tar.gz`. No verifier limit
> was changed.

Recorded command/input/tool observations:

- `u-kfunc-initcall-20261006/boot.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Tue Oct  6 09:07:41 UTC 2026
- `u-kfunc-initcall-20261006/order-boot.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Tue Oct  6 09:07:41 UTC 2026
- `u-kfunc-initcall-20261006/trace-boot.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Tue Oct  6 09:07:41 UTC 2026

Observed results (source statements, including failed attempts):

- `u-kfunc-initcall-20261006/retval-boot.log`: sh: write error: Invalid argument
- `u-kfunc-initcall-20261006/boot.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-kfunc-initcall-20261006/diagnosis.txt`: At boot, ebpfos_import_init registers SYSCALL set, then the TRACING registration exits before the set sort/copy; no generated TRACING import is observed admitted.
- `u-kfunc-initcall-20261006/boot.log`: Unknown kernel command line parameters "nokaslr", will be passed to user space.
- `u-kfunc-initcall-20261006/retval-boot.log`: funcgraph-duration
- `u-kfunc-initcall-20261006/retval-boot.log`: # CPU  DURATION                  FUNCTION CALLS
- `u-kfunc-initcall-20261006/retval-boot.log`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000000

The extract contains 26 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-kfunc-initcall-20261006.tar.gz.001.csv](u-kfunc-initcall-20261006.tar.gz.001.csv).
