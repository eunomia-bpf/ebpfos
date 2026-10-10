# Spills preserved a register class but lost its caller-frame identity

An effect analysis can retain the broad pointer class while losing which caller frame owns the referenced field. That loss becomes visible when an out-parameter effect crosses a call through a spilled and reloaded frame pointer.

## What happened

On 2026-09-20 [9c00cbe1](https://github.com/eunomia-bpf/ebpfos/commit/9c00cbe1) examined `results/upstream-jit-return-effects-snapshot-a760-kvm-20260920/`, whose KOperation BTF IDs were internally coherent but whose verifier run still failed after 1,694 instructions at packed instruction 717. Field +8 held a live arena pointer while +0 stayed zero. The producer fix `dd0dd01` handled the unspilled shape, but the scan kept a spilled register’s class without its frame identity. An always-on fixture pair differed by the spill; the whole-program scan found no cast at the failing site.

This is evidence about a retired bytecode-analysis implementation, not authority to restore its casts or fork verifier analyses. This lane did not rerun its host or KVM checks.

On September 20 [5be25ed6](https://github.com/eunomia-bpf/ebpfos/commit/5be25ed6989c05951609ce12a46209572f10b8cf) repaired a related loss after register-indexed arithmetic. The retired scan had tracked exact frame offsets; adding a scalar index discarded the frame relation. The patch kept frame identity with an unknown-offset marker, merged stored classes for that frame and added a caller/callee fixture expecting the later pointer load to be identified. This is a committed host-analysis control, not evidence here of its execution, stock admission or correct native object ownership. It illustrates why losing an exact offset need not erase the containing frame, and why that coarser fact alone must not grant a precise slot or pointer capability.

## Root cause

The analysis’s stored register fact omitted frame origin, so reloading the pointer broke attribution of a callee write to the caller’s field.

## Options and trade-offs

Keeping only pointer class is compact but loses ownership/location information. Following the complete origin and effect through source/IR spills and calls requires more analysis and can retain the correct value relation. Inserting a compensating bytecode cast changes admission without repairing the source effect and is excluded. P2/P4 require faithful C++ compilation; stock frame and lifetime restrictions remain real, and analysis cost is separate from runtime speed.

When exact displacement is unavailable, distinguish a retained frame origin from an established field extent. An unknown-offset write may affect multiple later loads, so a faithful compiler needs conservative effect propagation and separate bounds proof rather than the retired scan's compensating cast. [September 20 patch](https://github.com/eunomia-bpf/ebpfos/commit/5be25ed6989c05951609ce12a46209572f10b8cf).

## Decision and rule location

[Design Compilation](../design.md) owns source/IR effect preservation; [AGENTS.md](../../AGENTS.md) excludes the old packer and separate verifier analyses. This lesson records the missing analysis fact, not a new verifier rule.

## Notice it early

Pair a direct caller-frame reference with a spill/reload variant and compare producer stores, origin attribution and consumer reloads.

## Related lessons

[dropped out parameter effects](dropped-out-parameter-effects.md), [pointer roundtrip origin](pointer-roundtrip-origin.md), [bpf call abi](bpf-call-abi.md).
