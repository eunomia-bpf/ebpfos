# Separate function extractions duplicated shared source state

Independently extracting two functions with their globals can produce two definitions of the same source object. Linking those fragments then fails before the intended compiler control, while merging arbitrary equal initializers would risk changing Linux object identity.

## What happened

On 2026-10-10 [f187c14e](https://github.com/eunomia-bpf/ebpfos/commit/f187c14e) retained a per-CPU retirement host control whose separately extracted functions duplicated `__per_cpu_offset`. Linking reported `symbol multiply defined!`. Selecting `arch_asym_cpu_priority` and `sched_set_itmt_core_prio` together from one source module retained one definition; the corrected host control checked unchanged CPU arguments and selections.

Failed and corrected commands are in `results/u-percpu-retirement-20261010.tar.gz`; [the frozen U report](https://github.com/eunomia-bpf/ebpfos/blob/f187c14e/experiments/u-imports/STATUS.md) records seven host controls/1,436 checks and builds of both compiler consumers for the overall retirement step. Those totals do not establish stock admission, per-CPU section-base production or execution of these extracted functions. This lane did not rerun the control.

## Root cause

Two independent extractions each carried the same definition before linking. The observed error is duplicate source storage, distinct from omitting a definition or LLVM assigning separate identities to equivalent unit types.

## Options and trade-offs

Selecting both roots together is a small diagnostic repair that preserves one source definition. Keeping duplicate writable objects changes sharing; blindly coalescing equal initializers can merge objects Linux intended to keep separate. A general linker must retain source ownership/linkage and map references to the intended definition, at additional compiler effort. None of these host choices grants verifier pointer authority or improves measured runtime cost. They fit [Design P2/P4 Compilation and in-place data](../design.md); per-CPU representation remains unchanged.

## Decision and rule location

The recorded control selects both canonical functions in one extraction. [Design Compilation](../design.md) owns source units and data identity; [AGENTS.md](../../AGENTS.md) distinguishes host diagnostics from execution. The [per-CPU idiom](../idioms/per-cpu-pointers.md) retains the unresolved stock producer obligation.

## Notice it early

Inspect definitions in every extracted fragment before linking and distinguish a missing symbol from a multiply defined symbol. Select related diagnostic roots together when they intentionally share one source global.

## Related lessons

[Missing extracted definition](extracted-global-definition.md), [private storage identity](compiler-private-storage-identity.md), [separate LLVM unit types](llvm-unit-type-identity.md), [per-CPU instance arrays](percpu-instance-arrays.md).
