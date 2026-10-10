# Extracting a caller left its source global as an extern

Selecting a function and its helpers for an execution control does not necessarily retain the definition of storage they reference. An external declaration preserves a name and type while losing the initializer and loadable source object.

## What happened

The 2026-10-10 public-result control recorded in [dd62a596](https://github.com/eunomia-bpf/ebpfos/commit/dd62a596) selected containing functions with `llvm-extract` but left `register_effect` as an external declaration. Libbpf rejected the missing BTF extern before any eBPF case ran. Selecting the global definition as well preserved its initializer and volatile accesses; corrected separate KVM runs matched 4,096 native/eBPF pairs. Failed and corrected logs, frozen source and commands are in `results/v-pure-results-20261010.tar.gz`; [rule report](../../experiments/v-verifier/WHOLE-IMAGE.md). These are diagnostic extraction results, not a whole-image gain.

The U per-CPU retirement host control hit the converse failure: linking two
independently extracted functions duplicated their shared `__per_cpu_offset`
definition (`symbol multiply defined!`). Selecting `arch_asym_cpu_priority`
and `sched_set_itmt_core_prio` from one source module retains one definition;
the corrected host control checks unchanged CPU arguments and selections.
Raw failed and corrected commands: `results/u-percpu-retirement-20261010.tar.gz`.
This is no verifier admission or execution result.

## Root cause

The extraction selection included callable bodies but omitted the referenced storage definition. Unlike the earlier shared-state visibility bug, this failure occurred at load preparation rather than O2 deleting a now-private source effect.

## Options and trade-offs

Keeping only declarations makes a small object but requires a real external binding, which this separate diagnostic did not provide. Selecting the original definition adds its storage and metadata while retaining the tested initializer and effects. Replacing it with a newly invented map or zero value is easy but changes the oracle's subject. Whole-image extraction must preserve actual shared-object identity rather than duplicate definitions per caller. That requires compiler/linker analysis and fits [Design one typed memory and P4](../design.md). This repair changes neither stock semantics nor measured product performance.

## Decision and rule location

The control retains the actual global definition. [Design Compilation and Data stays where it is](../design.md) owns source storage identity; [AGENTS.md](../../AGENTS.md) owns honest setup and execution reporting. General component storage linking remains a separate obligation.

## Notice it early

Inspect definitions, initializers, ELF sections and BTF extern diagnostics before launching differential execution. A source name in extracted IR is insufficient; compare the actual reads and writes on both sides.

## Related lessons

[Shared-state extraction](shared-state-extraction.md), [private storage identity](compiler-private-storage-identity.md), [global-map layout](px2-global-map-layout.md), [public aggregate calls](public-aggregate-call-binding.md).
