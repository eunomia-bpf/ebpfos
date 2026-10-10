# Writer overlap overrode a conflicting typed registration target

An ops table's callbacks can overlap an object's writers without making that object the table's owner. A heuristic overlap winner cannot override an observed typed store into a different object.

## What happened

On October 4 at 13:29 UTC, fc1578bf repaired discovery's fallback from typed registration to writer overlap. The whole status records pnp_bus_type becoming unassigned because its typed target conflicted with the overlap winner. Assigned tables fell 503→502, corroborated BTF tables 279→278 and typed cross-component imports 14,730→14,717; BusyBox assignments remained 571/1,031. Raw: results/m3-component-typed-target-conflict-20261004/comparison.json. The host fixture includes a typed store to other and an opaque store while callbacks write state; it now reports conflicting_typed_target. These are static discovery results, with no new execution or stock admission. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/STATUS.md), [source repair and conflicting-target control](https://github.com/eunomia-bpf/ebpfos/commit/fc1578bf), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/README.md).

## Root cause

When exact target evidence did not finish owner selection, the generator selected the unique callback/writer-overlap winner without checking whether that object appeared among the known typed targets. The source repair retains the union of conflicting target names and withholds the assignment. Inference: a weaker fallback was allowed to contradict stronger evidence rather than preserve the uncertainty. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/STATUS.md), [source repair and conflicting-target control](https://github.com/eunomia-bpf/ebpfos/commit/fc1578bf), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/README.md).

## Options and trade-offs

Always taking the overlap winner is cheap and gives more assignments, but loses Linux's actual registration destination. Requiring only complete exact typed registration avoids false assignments at reduced coverage. The chosen historical refinement retained overlap as candidate evidence only when it did not conflict with observed targets; opaque stores and unresolved aliases still prevented a proof of exclusivity. Additional target/alias analysis costs compiler effort, with no measured runtime performance change. A stock-admitted callback signature says nothing about which object owns registration or all field writes. Today's [Design Components, data and versions](../design.md) requires actual source ownership rather than promoting this discovery heuristic to write permission. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/STATUS.md), [source repair and conflicting-target control](https://github.com/eunomia-bpf/ebpfos/commit/fc1578bf), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/README.md).

## Decision and rule location

The historical generator reports conflicting typed targets instead of selecting the overlap owner. [Design Components, data and versions](../design.md) owns field ownership and typed boundaries; [AGENTS.md](../../AGENTS.md) owns unchanged stock semantics and source fidelity. The recorded selection defect was repaired; alias, lifetime, synchronization and compiled-provider ownership remain open. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/STATUS.md), [source repair and conflicting-target control](https://github.com/eunomia-bpf/ebpfos/commit/fc1578bf), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/README.md).

## Notice it early

Give one table callbacks that strongly overlap object A's writers, a real typed destination in object B, and an additional opaque destination. Check that the known conflict survives fallback selection and remains visible in the unassigned view. Compare assignments/imports separately from actual admitted source bodies. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/STATUS.md), [source repair and conflicting-target control](https://github.com/eunomia-bpf/ebpfos/commit/fc1578bf), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/fc1578bf/experiments/m3-components/README.md).
