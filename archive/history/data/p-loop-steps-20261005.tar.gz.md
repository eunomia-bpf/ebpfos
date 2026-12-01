# p-loop-steps-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-steps-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 4,710,400 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/README.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/README.md):

> The four-vCPU KVM pair uses the original canonical `set_dumpable` body from
> `/workspaces/canonical/20261004-f696333e3/linked-ir.bc`, after the existing
> section and MC instruction passes. The control fails stock verification with
> `infinite loop detected`; the checkpointed body is admitted and executes,
> leaving the private `mm.flags` word equal to 1 and all other words unchanged.
> The separate 129-iteration fixture checks three provider entries per logical
> call: **129 entries / 43 calls**, final counter **128**. The source fixture
> completed **52 calls** and checked its full private memory result.
> BusyBox prints the expected output, and
> there are no additional native fallbacks after publication. Raw evidence:
> `results/p-loop-steps-20261005/`, particularly `final-{control,source,steps}/`
> and `compiler/`. LLVM/Clang 18.1.3; Linux 7.1.8; image hashes are in each run.
> The image uses the canonical config with LTO disabled for this mechanism build.
> It includes V's concurrent pointer-tag source additions; the paired control
> and lifted object use the same image. P changed no verifier code or limits.

Recorded command/input/tool observations:

- `p-loop-steps-20261005/final-steps/console.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Mon Oct  5 00:33:42 UTC 2026
- `p-loop-steps-20261005/final-source/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Mon Oct  5 00:33:42 UTC 2026
- `p-loop-steps-20261005/final-control/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Mon Oct  5 00:33:42 UTC 2026

Observed results (source statements, including failed attempts):

- `p-loop-steps-20261005/final-control/console.log`: libbpf: prog 'step_entry': BPF program load failed: -EINVAL
- `p-loop-steps-20261005/final-control/console.log`: libbpf: prog 'step_entry': failed to load: -EINVAL
- `p-loop-steps-20261005/final-steps/qemu-exit-code.txt`: 0
- `p-loop-steps-20261005/final-steps/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-loop-steps-20261005/final-steps/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-loop-steps-20261005/compiler/differential.log`: LOOP_STEPS_DIFFERENTIAL_PASS cases=1000 chunk=64 prelude=once
- `p-loop-steps-20261005/compiler/steps.log`: LOOP_STEPS_KVM_PASS /workspaces/repository/results/p-loop-steps-20261005/final-steps
- `p-loop-steps-20261005/compiler/source.log`: LOOP_STEPS_KVM_PASS /workspaces/repository/results/p-loop-steps-20261005/final-source

The extract contains 36 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 17 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-steps-20261005.tar.gz.001.csv](p-loop-steps-20261005.tar.gz.001.csv).
