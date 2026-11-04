# Stateless replacement required dummy state-migration hooks

A replacement API can impose a state schema and export/import callbacks on code that has no state to migrate. Dummy callbacks conceal the real distinction between code publication and a data-layout transition.

## What happened

On 2026-10-01, 0c19aa52 changed the old runtime's registration from requiring a non-null schema and all state callbacks to allowing none for stateless contracts. If any state callback is present, that historical API still requires the complete set. Its runtime-control test registered with a null schema, published V1 then V2, and observed epoch two. The contemporaneous status records seven real four-vCPU KVM tests passing at results/kvm-test-20261001T234515Z/, with build log results/r-stateless-control-final-20261001/make-kvm-test.log. This was userspace control of native/eBPF routes, not a compiled runtime or a general switching proof. [Repair and control](https://github.com/eunomia-bpf/ebpfos/commit/0c19aa52), [whole contemporary runtime description](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/README.md), [KVM status](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/STATUS.md).

## Root cause

Inference from the registration condition and repair: a common stateful protocol was treated as mandatory for every code change. Statelessness concerns migration state; it does not remove in-flight calls, effects or retirement obligations. [Repair and control](https://github.com/eunomia-bpf/ebpfos/commit/0c19aa52), [whole contemporary runtime description](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/README.md), [KVM status](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/STATUS.md).

## Options and trade-offs

Dummy empty schemas/hooks require little implementation but add misleading protocol work. Omitting every state hook for a genuinely stateless transition simplifies publication while retaining admission, quiescence, resume and publication. Omitting only some hooks for a stateful object can strand candidate or exported resources. Today's compiler must identify the actual data/effect obligations, which costs source analysis but preserves Linux behavior. A no-state fixture proves neither stock closure admission nor free switching; no performance gain was measured here. [Repair and control](https://github.com/eunomia-bpf/ebpfos/commit/0c19aa52), [whole contemporary runtime description](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/README.md), [KVM status](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/STATUS.md).

## Decision and rule location

The historical runtime supported both complete stateful and hook-free stateless contracts. [Design Safety and Components](../../docs/design.md) now governs compiled replacement: migrating changed data and preserving effects are distinct obligations. The retired userspace API is not restored. [Repair and control](https://github.com/eunomia-bpf/ebpfos/commit/0c19aa52), [whole contemporary runtime description](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/README.md), [KVM status](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/STATUS.md).

## Notice it early

Exercise a code-only version change with no data-layout change, then a genuinely stateful change. Inspect which source state and registrations survive each transition; an empty state snapshot does not show that effects or old calls have disappeared. [Repair and control](https://github.com/eunomia-bpf/ebpfos/commit/0c19aa52), [whole contemporary runtime description](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/README.md), [KVM status](https://github.com/eunomia-bpf/ebpfos/blob/0c19aa52/runtime/STATUS.md).
