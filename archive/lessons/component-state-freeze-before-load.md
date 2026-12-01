# The historical component loader required freezing its state map

A correctly sized and initialized map can still fail a program’s actual load contract. The old component mode required its state map to be frozen before loading; creating and populating the map did not meet that precondition.

## What happened

On 2026-10-01, 2fd155b3 records `results/e3-provider-20261001T085235Z/` rejecting with “eBPFOS component state map must be frozen before program load”. The corrected loader created and updated the array map, called ebpfos_map_freeze, then loaded the 65,696-byte-state adapter. `results/e3-provider-20261001T085302Z/` retained the successful program FD, though printk split the shell’s pass token. These are distinct setup and transport failures. No package publication, migration or invocation of a live object was established. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [corrected loader](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/provider-load.c).

## Root cause

The diagnostic loader omitted the state-map preparation required by that historical component flag. Inference: map existence and source layout were mistaken for completion of its load-time state contract. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [corrected loader](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/provider-load.c).

## Options and trade-offs

Following the actual freeze-before-load ordering costs a small setup change and made this diagnostic loadable. Blindly freezing every shared Linux object is not a general representation or ownership proof; omitting a real consumer precondition leaves the load invalid. Rebuilding the verifier around mutable custom state is excluded. Today’s compiled constructors, source write authority, type versions and unchanged stock memory checks establish the real data contract. No runtime cost or source fidelity result was measured by this loader repair. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [corrected loader](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/provider-load.c).

## Decision and rule location

The old loader ordered update, freeze and load explicitly. Its provider mode was retired in [design](../../docs/design.md); this lesson preserves its failure rather than introducing a freeze gate into the current product. [CONTRIBUTING.md](../../CONTRIBUTING.md) requires checks to protect an actual safety property or observed bug. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [corrected loader](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/provider-load.c).

## Notice it early

Trace state preparation through create, initialization, required map attributes and program load. Keep preparation errno/diagnostics separate from stock instruction checks and from later invocation evidence. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [corrected loader](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/provider-load.c).
