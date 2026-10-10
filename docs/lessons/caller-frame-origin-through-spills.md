# Spills preserved a register class but lost its caller-frame identity

An effect analysis can retain the broad pointer class while losing which caller frame owns the referenced field. That loss becomes visible when an out-parameter effect crosses a call through a spilled and reloaded frame pointer.

## What happened

An earlier origin repair appears on 2026-09-01. [1eec1d2a](https://github.com/eunomia-bpf/ebpfos/commit/1eec1d2a9c54d77d254311be0c3284f9f8fc7fbc) made the old pointer-use search retain exact aligned eight-byte spill slots across a call that received no stack address. Its fixture stores the searched value at −16, overwrites its register, calls the time helper, reloads and dereferences it; a disjoint four-byte write preserves the slot, while a write at −12 overlaps and kills it. The scan conservatively discarded caller-side slot facts if a stack address was passed to a call, and gave a followed callee a fresh frame. It therefore still could not follow a caller-stored pointer through a callee's stack-object argument. [Whole initial patch](https://github.com/eunomia-bpf/ebpfos/commit/1eec1d2a9c54d77d254311be0c3284f9f8fc7fbc).

[6d768e76](https://github.com/eunomia-bpf/ebpfos/commit/6d768e76a797e1a91a08886b0af92a4c3eb9814b), later that day, explored an exact caller-stack argument view separately from the callee's own frame. The caller stores a pointer into its local object's +8 field and passes the object; the callee reloads +8 and dereferences it. Committed negative controls use a different field, an intervening overwrite and the callee's own R10−8 slot. In the inherited view R10 has no caller-relative origin, preventing the callee's own frame from borrowing the caller's slot fact. Caller-side facts are still cleared after the call because the callee may write that object. These fixtures and transfer rules are inspected source evidence, with no guest execution claimed by either patch. They precede the later effect scanner below; they do not show that its frame-origin gap was already fixed. [Complete patch and caller/callee controls](https://github.com/eunomia-bpf/ebpfos/commit/6d768e76a797e1a91a08886b0af92a4c3eb9814b).

On 2026-09-20 [9c00cbe1](https://github.com/eunomia-bpf/ebpfos/commit/9c00cbe1) examined `results/upstream-jit-return-effects-snapshot-a760-kvm-20260920/`, whose KOperation BTF IDs were internally coherent but whose verifier run still failed after 1,694 instructions at packed instruction 717. Field +8 held a live arena pointer while +0 stayed zero. The producer fix `dd0dd01` handled the unspilled shape, but the scan kept a spilled register’s class without its frame identity. An always-on fixture pair differed by the spill; the whole-program scan found no cast at the failing site.

This is evidence about a retired bytecode-analysis implementation, not authority to restore its casts or fork verifier analyses. This lane did not rerun its host or KVM checks.

On September 20 [5be25ed6](https://github.com/eunomia-bpf/ebpfos/commit/5be25ed6989c05951609ce12a46209572f10b8cf) repaired a related loss after register-indexed arithmetic. The retired scan had tracked exact frame offsets; adding a scalar index discarded the frame relation. The patch kept frame identity with an unknown-offset marker, merged stored classes for that frame and added a caller/callee fixture expecting the later pointer load to be identified. This is a committed host-analysis control, not evidence here of its execution, stock admission or correct native object ownership. It illustrates why losing an exact offset need not erase the containing frame, and why that coarser fact alone must not grant a precise slot or pointer capability.

## Root cause

The analysis’s stored register fact omitted frame origin, so reloading the pointer broke attribution of a callee write to the caller’s field.

## Options and trade-offs

Keeping only pointer class is compact but loses ownership/location information. Following the complete origin and effect through source/IR spills and calls requires more analysis and can retain the correct value relation. Inserting a compensating bytecode cast changes admission without repairing the source effect and is excluded. P2/P4 require faithful C++ compilation; stock frame and lifetime restrictions remain real, and analysis cost is separate from runtime speed.

When exact displacement is unavailable, distinguish a retained frame origin from an established field extent. An unknown-offset write may affect multiple later loads, so a faithful compiler needs conservative effect propagation and separate bounds proof rather than the retired scan's compensating cast. [September 20 patch](https://github.com/eunomia-bpf/ebpfos/commit/5be25ed6989c05951609ce12a46209572f10b8cf).

A slot number is meaningful only in its owning frame; passing an exact caller-object view costs interprocedural analysis but does not transfer all caller facts into the callee's local frame. Discarding all escaped-slot facts is conservative and loses useful flow, while retaining them after an unknown callee can write would invent a value relation. Tracking complete source object origin and actual effects is more work and fits current LLVM lowering; the September host search measured no runtime benefit and supplies no new pointer authority. [September 1 call transfer](https://github.com/eunomia-bpf/ebpfos/commit/6d768e76a797e1a91a08886b0af92a4c3eb9814b), [design P2–P4](../design.md).

## Decision and rule location

[Design Compilation](../design.md) owns source/IR effect preservation; [AGENTS.md](../../AGENTS.md) excludes the old packer and separate verifier analyses. This lesson records the missing analysis fact, not a new verifier rule.

## Notice it early

Pair a direct caller-frame reference with a spill/reload variant and compare producer stores, origin attribution and consumer reloads.

Include a same-offset callee-local slot as a negative control, partial overlapping writes, disjoint writes and a caller object passed to a writing callee. A positive search before the call does not justify retaining the same value after it. [Historical fixtures](https://github.com/eunomia-bpf/ebpfos/commit/6d768e76a797e1a91a08886b0af92a4c3eb9814b), [overlap control](https://github.com/eunomia-bpf/ebpfos/commit/1eec1d2a9c54d77d254311be0c3284f9f8fc7fbc).

## Related lessons

[dropped out parameter effects](dropped-out-parameter-effects.md), [pointer roundtrip origin](pointer-roundtrip-origin.md), [bpf call abi](bpf-call-abi.md).
