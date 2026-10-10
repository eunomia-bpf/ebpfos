# Repeated narrow contracts signaled a memory-model gap

If each new source record needs another narrow write or pointer contract, the compiler may be adapting to a model that cannot express the intended in-place typed kernel memory.

## What happened

The 2026-10-09 [kernel-write design](../idioms/kernel-writes.md) and [U archive](../history/2026-10-10-u-imports-rounds.md) record optional writers, constructors, pointer markers, record links and targeted stock controls. The archive freezes new narrow contracts while testing the operator-approved typed-object memory model; the `init_rt_rq` pilot had a native run but zero eBPF cases after a wrong BTF name. [Implementation U](../implementation.md) assigns BTF-typed pointers, pointer-chain reads and L1 field authority as the deciding control. The original lessons explicitly calls this a model question.

The earlier [2026-10-06 scalar-write pilots](../history/toolchain-before-end-state/m2-native-field-routes/WRITE-PILOTS.md) already separated field permission from pointer facts: exact five scalar-field declarations admitted both complete source bodies only with the retired borrowed native-context entry. The independently checked global `linux_binprm` argument still rejected as untrusted despite its exact field grant; absent declarations and wrong-width declarations also rejected. Paired KVM executed 46 compiled calls across the two pilots with matching BusyBox output. The declarations were explicit reviewed input, not inferred ownership; source synchronization and lifetime remained native. Raw: `results/m2-write-pilots-20261006.tar.gz`. This preserves the negative control without importing the retired entry mode into today's compiled-kernel design.

## Stock control added on 2026-10-10

The [typed-memory control](../../tests/typed-kernel-memory/README.md) admits
ordinary typed pointer chains and a real per-CPU field write, but the same L1
field hook also admits scalar `7` into a pointer slot (six processed
instructions). The unsafe program was never executed and the candidate patch
was reversed. The upstream hook has neither the stored-value register nor the
current subprogram; field identity alone therefore cannot establish safe
pointer updates or per-function authority. Deprecated walked BTF pointers
also do not establish destination lifetime. Keep this as an open model problem,
not a new narrow contract or a union of functions' permissions.

The control's setup and emission findings have their own files: [configuration/layout cohort](configured-btf-layout-cohort.md), [named BTF parameters](unnamed-btf-function-parameters.md), [userspace oracle stack alignment](native-oracle-module-stack-alignment.md), [source read width/alignment](source-load-width-and-alignment.md), and [typed helpers versus emitted instructions](typed-helper-versus-instruction-emission.md). The unsafe admitted pointer-store recurrence is recorded with the [field-value safety lesson](px2-field-authority-value-type.md).

Evidence: [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97), `results/u-typed-memory-20261010.tar.gz` (failed attempts, corrected serial/verifier logs, configuration identity, BPF and JIT exports), retained `results/u-typed-memory-20261010/summary.json`.

## Root cause

Inference: local pattern coverage was growing around the same provenance and write-authority mismatch. The contracts’ scoped successes do not establish a general shared-memory model.

## Options and trade-offs

More narrow rules are practical for closed fixtures but increase effort and exclusions without necessarily preserving general Linux sharing. Broadly trusted memory is convenient and unsound without type, extent, lifetime and exact source writes. A coherent typed-object model with a small stock KVM control clarifies feasibility before compiler rollout; it fits P3/P4 and avoids copies, but acceptance and performance remain open.

## Decision and rule location

[Implementation lane rules and U memory-model task](../implementation.md) require the half-page rule and stock control; [design function/type authority](../design.md) remains the required property.

## Notice it early

When another contract repeats the same bounds/provenance shape, compare the actual stock pointer kind against the intended kernel object model. Do not count a prepared fixture as execution.

## Related lessons

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [percpu delta](percpu-delta.md), [function type safety units](function-type-safety-units.md).
