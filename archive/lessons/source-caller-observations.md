# A replacement wrapper changed the caller observed by source code

Kernel code using a return-address intrinsic observes its call context. Substituting a wrapper's or BPF entry's frame for the original source caller can change tracing, accounting or source control flow even when ordinary parameters and results match.

## What happened

On 2026-10-05 [235bf7f6](https://github.com/eunomia-bpf/ebpfos/commit/235bf7f6) and the [source-caller record](../history/toolchain-before-end-state/p-source-caller/README.md) identify LLVM `returnaddress(0)`/ISD RETURNADDR, not an x86 MC instruction. A transitional invocation query retained the selected root's original PC across nested scopes and bounded steps. It excluded helper/deeper-frame observations and ordinary additional callers. Full-width native comparisons covered 100,000 inputs; a KVM fixture covered 10,000 low-32-bit caller observations. The current 1,028-root cohort stayed 147 compiled/12 admitted, with running unmeasured. The [checked-context follow-up](../history/toolchain-before-end-state/p-source-caller/CONTEXT-ENTRY.md) measured 747 to 748 compiled, but 19 admissions and 16 clean-running providers unchanged. Raw: `results/p-source-caller-20261005/`, `results/p-caller-residue-20261005.tar.gz`.

## Root cause

The 2026-10-06 [MC stack-CALL record](../history/2026-10-10-p-planner-rounds.md#stack-calls) caught a related wrong turn: recognizing a save/restore wrapper's nullary C ABI did not justify calling its underlying C target directly. That target could observe the wrapper's return site/frame. The discarded underlying-callee candidate was neither guest-executed nor committed; the final rule preserved the original assembly wrapper and exactly one effect. Twenty thousand native comparisons included callee-observed return sites. In the matching 1,006-root stock/composed replay six CALL roots reached compilation and then failed missing native BTF; the seventh extra compilation was an incidental no_cfi-reader improvement. Admissions/running stayed 22/21. Raw `results/p-stack-calls-20261006.tar.gz` retains the rejected candidate, final compiler rule and controls. Preserving an assembly target was semantically necessary in that route; today's all-eBPF implementation must compile its observable behavior rather than restore a native import.

Inference: lowering preserved the value ABI but not the source's implicit caller-state input. Native fallback itself required a tail transfer to avoid adding another observed frame. The original fix was entry-specific and did not solve arbitrary source call chains.

## Options and trade-offs

A constant or current BPF frame is cheap and can change source behavior. Native invocation capture preserved the tested root but introduced a retired bridge and failed the all-eBPF architecture. A generic compiled representation of source caller observations needs compiler/context analysis and tests of actual compiled callers; it may require extra state and affects code quality. The recorded query is an address observation, not a typed memory capability. [Design P1/P2/P4/P7](../../docs/design.md) retains those obligations without authorizing scalar-to-pointer access or native services.

## Decision and rule location

[Design Not part of the design](../../docs/design.md) removes native entries and argument services; Compilation and P4 own faithful source observations. General compiled caller-state semantics remain open. The old root-only controls are evidence of the problem, not a solution to restore.

## Notice it early

Inventory return/frame-address intrinsics before backend selection. Compare helper and root callers, nesting, recursion and re-entry, with full-width observations where claimed.

## Related lessons

[BPF call ABI](bpf-call-abi.md), [native caller bridges](native-caller-bridges.md), [loop continuation snapshots](checkpoint-scalar-snapshots.md).
