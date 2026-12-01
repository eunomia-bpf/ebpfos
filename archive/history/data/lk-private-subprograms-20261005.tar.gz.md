# lk-private-subprograms-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-private-subprograms-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 1,691,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Current 990/6506 four-vCPU KVM: old de109 recipe moves from libbpf **-4005** to
> valid-BTF stock typed-entry refusal **`R3 type=scalar expected=fp`**, verifier
> **1,667 us**. R/I/V should retain that first failure: earlier `_raw_spin_lock_irqsave`
> authority failure followed libbpf's optional-BTF drop and is not the final
> typed result. **0 cohort programs / 0 cohort admissions / costs unmeasured /
> BusyBox composed 0**, no fresh matching-image or running gain. Actual R,
> rebuilt and finalized executable sections are identical. Raw
> `results/lk-private-subprograms-20261005/` includes all failed attempts.

Recorded command/input/tool observations:

- `lk-private-subprograms-20261005/host-final/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/source.c -o /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/source.bc
- `lk-private-subprograms-20261005/host-final/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/r-de109-route/compiler/lifter.so -passes=p-x86-lower,verify /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/source.bc -o /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/before.bc
- `lk-private-subprograms-20261005/host-final/commands.log`: P_X86_LOWER changed=1 unmapped=0

Observed results (source statements, including failed attempts):

- `lk-private-subprograms-20261005/cputime-kvm-btf/console.log`: libbpf: prog 'ebpfos_program': failed to relocate calls: -4005
- `lk-private-subprograms-20261005/cputime-kvm-btf/console.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EACCES
- `lk-private-subprograms-20261005/host-final/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/r-de109-route/compiler/lifter.so -passes=p-x86-lower,verify /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/source.bc -o /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/before.bc
- `lk-private-subprograms-20261005/host-final/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/lk-component-linker/subprograms.so -passes=ebpfos-component-subprograms,verify /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/before.bc -o /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/after.bc
- `lk-private-subprograms-20261005/host-final/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/lk-component-linker/subprograms.so -passes=ebpfos-component-subprograms,verify /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/after.bc -o /workspaces/repository/.build/lk-component-linker/private-subprograms/fixture/repeated.bc
- `lk-private-subprograms-20261005/fixture-kvm-final/console.log.gz`: [11] FUNC p.lift.div64 type_id=8 Invalid arg#1
- `lk-private-subprograms-20261005/fixture-kvm-final/console.log.gz`: libbpf: Error loading .BTF into kernel: -EINVAL. BTF is optional, ignoring.
- `lk-private-subprograms-20261005/fixture-kvm-final/console.log.gz`: mark_precise: frame1: regs=r5 stack= before 26: (bf) r8 =qemu-system-x86_64: terminating on signal 15 from pid 1463233 (timeout)

The extract contains 12,707 observation/field/table rows from 50 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 236 regular files and read 166 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-private-subprograms-20261005.tar.gz.001.csv](lk-private-subprograms-20261005.tar.gz.001.csv), [lk-private-subprograms-20261005.tar.gz.002.csv](lk-private-subprograms-20261005.tar.gz.002.csv).
