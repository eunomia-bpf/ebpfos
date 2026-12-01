# p-loop-entry-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-entry-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 4,714,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/ENTRY.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/ENTRY.md):

> Raw output: `results/p-loop-entry-20261005/{control,steps,resume,compiler}/`.
> The native comparisons are in `compiler/differential.log`; production compile
> and copy-in rejection are in `compiler/{production,copyin-rejection}.log`.
> LLVM/Clang 18.1.3; reused Linux 7.1.8 image SHA-256
> `fdbcccaffc174a184149d0f28484eef18e477f08fe55ff26292a27a144cbe3a6`.
> This is the prior mechanism image (LTO disabled, concurrent V pointer-tag
> additions), with no new kernel build or verifier change.

Recorded command/input/tool observations:

- `p-loop-entry-20261005/resume/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Mon Oct  5 00:33:42 UTC 2026
- `p-loop-entry-20261005/steps/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Mon Oct  5 00:33:42 UTC 2026
- `p-loop-entry-20261005/control/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Mon Oct  5 00:33:42 UTC 2026

Observed results (source statements, including failed attempts):

- `p-loop-entry-20261005/compiler/copyin-rejection.log`: ValueError: set_dumpable: loop steps currently require a void root with direct in-place arguments; staged output storage cannot survive provider re-entry
- `p-loop-entry-20261005/control/console.log`: libbpf: prog 'step_entry': BPF program load failed: -EINVAL
- `p-loop-entry-20261005/resume/qemu-exit-code.txt`: 0
- `p-loop-entry-20261005/resume/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-loop-entry-20261005/resume/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-loop-entry-20261005/control/console.log`: infinite loop detected at insn 36
- `p-loop-entry-20261005/control/console.log`: processed 43 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `p-loop-entry-20261005/control/console.log`: FUNCTION_ROUTE_FAIL stock verifier errno=22

The extract contains 41 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 19 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-entry-20261005.tar.gz.001.csv](p-loop-entry-20261005.tar.gz.001.csv).
