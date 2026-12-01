# p-loop-typed-entry-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-typed-entry-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/TYPED.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/TYPED.md):

> LLVM/Clang **18.1.3**. The KVM regression reuses the Linux **7.1.8** image in
> `.build/p-loop-kernel/arch/x86/boot/bzImage`, SHA-256
> `fdbcccaffc174a184149d0f28484eef18e477f08fe55ff26292a27a144cbe3a6`.
> Raw: `results/p-loop-typed-entry-20261005/{existing.log,typed-complete.log,
> canonical-host.log,kvm-regression/}`. The canonical diagnostic object stays
> under `.build/p-loop-steps/direct/`; large intermediate IR is deleted.

Recorded command/input/tool observations:

- `p-loop-typed-entry-20261005/kvm-regression/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Mon Oct  5 00:33:42 UTC 2026

Observed results (source statements, including failed attempts):

- `p-loop-typed-entry-20261005/kvm-regression/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-loop-typed-entry-20261005/kvm-regression/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-loop-typed-entry-20261005/kvm-regression.log`: LOOP_STEPS_KVM_PASS /workspaces/repository/results/p-loop-typed-entry-20261005/kvm-regression
- `p-loop-typed-entry-20261005/typed.log`: LOOP_DIRECT_VOID_PASS cases=1000 prelude=once
- `p-loop-typed-entry-20261005/typed.log`: LOOP_DIRECT_RESULT_PASS cases=1000 result=final-only
- `p-loop-typed-entry-20261005/existing.log`: LOOP_ENTRY_DIFFERENTIAL_PASS cases=1000 chunk=64 prelude=once
- `p-loop-typed-entry-20261005/existing.log`: LOOP_CFG_DIFFERENTIAL_PASS cases=1000 result=final-only exits=early-and-normal
- `p-loop-typed-entry-20261005/existing.log`: LOOP_MEMORY_DIFFERENTIAL_PASS cases=1000 chunk=64 prelude=once

The extract contains 69 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-typed-entry-20261005.tar.gz.001.csv](p-loop-typed-entry-20261005.tar.gz.001.csv).
