# Spills preserved a register class but lost its caller-frame identity

An effect analysis can retain the broad pointer class while losing which caller frame owns the referenced field. That loss becomes visible when an out-parameter effect crosses a call through a spilled and reloaded frame pointer.

## What happened

An earlier origin repair appears on 2026-09-01. [1eec1d2a](https://github.com/eunomia-bpf/ebpfos/commit/1eec1d2a9c54d77d254311be0c3284f9f8fc7fbc) made the old pointer-use search retain exact aligned eight-byte spill slots across a call that received no stack address. Its fixture stores the searched value at −16, overwrites its register, calls the time helper, reloads and dereferences it; a disjoint four-byte write preserves the slot, while a write at −12 overlaps and kills it. The scan conservatively discarded caller-side slot facts if a stack address was passed to a call, and gave a followed callee a fresh frame. It therefore still could not follow a caller-stored pointer through a callee's stack-object argument. [Whole initial patch](https://github.com/eunomia-bpf/ebpfos/commit/1eec1d2a9c54d77d254311be0c3284f9f8fc7fbc).

Between those repairs, [f689a2dc](https://github.com/eunomia-bpf/ebpfos/commit/f689a2dce54dd5e08c55e10d06ea109accbe2d35) separated a stack-address must-analysis from object-pointer classification. Previously the pointer-load candidate filter preserved a full-width stack fill only when its base register was R10; a callee receiving a caller-stack address in R1 could fall into the object-pointer candidate path. The repair propagates stack-address argument masks through the retained single-incoming call forest, preserves constant displacement, intersects facts at joins and drops them on unsupported writes. The load filter then exempts loads through any proven stack-address base. This is inspected analysis/selection code in the retired packager, not a stock-verifier defect or new pointer authority. [Complete source repair](https://github.com/eunomia-bpf/ebpfos/commit/f689a2dce54dd5e08c55e10d06ea109accbe2d35).

Its authored fixture passes R10−56 as R1, copies it to the callee's R5 and loads a word through R5. It expects R5 to retain the stack-address class and expressly withholds a pointer fact for the loaded R1. Register clobber and a join with a scalar alternative remove the R5 fact. Thus “this address points into a stack frame” and “this slot contains a live pointer” remain separate observations; the intermediate repair supplies neither exact caller-relative displacement nor slot contents to this must-analysis. There is no KVM run, original raw scalarization failure or tested whole source-call closure in this two-file patch. The subsequent exact caller-view search below addresses another part of that missing relation. [Actual fixture and assertions](https://github.com/eunomia-bpf/ebpfos/blob/f689a2dce54dd5e08c55e10d06ea109accbe2d35/tests/target-upstream-jit-request/test_pointer_provenance.py).

[6d768e76](https://github.com/eunomia-bpf/ebpfos/commit/6d768e76a797e1a91a08886b0af92a4c3eb9814b), later that day, explored an exact caller-stack argument view separately from the callee's own frame. The caller stores a pointer into its local object's +8 field and passes the object; the callee reloads +8 and dereferences it. Committed negative controls use a different field, an intervening overwrite and the callee's own R10−8 slot. In the inherited view R10 has no caller-relative origin, preventing the callee's own frame from borrowing the caller's slot fact. Caller-side facts are still cleared after the call because the callee may write that object. These fixtures and transfer rules are inspected source evidence, with no guest execution claimed by either patch. They precede the later effect scanner below; they do not show that its frame-origin gap was already fixed. [Complete patch and caller/callee controls](https://github.com/eunomia-bpf/ebpfos/commit/6d768e76a797e1a91a08886b0af92a4c3eb9814b).

On 2026-09-20 [9c00cbe1](https://github.com/eunomia-bpf/ebpfos/commit/9c00cbe1) examined `results/upstream-jit-return-effects-snapshot-a760-kvm-20260920/`, whose KOperation BTF IDs were internally coherent but whose verifier run still failed after 1,694 instructions at packed instruction 717. Field +8 held a live arena pointer while +0 stayed zero. The producer fix `dd0dd01` handled the unspilled shape, but the scan kept a spilled register’s class without its frame identity. An always-on fixture pair differed by the spill; the whole-program scan found no cast at the failing site.

This is evidence about a retired bytecode-analysis implementation, not authority to restore its casts or fork verifier analyses. This workstream did not rerun its host or KVM checks.

On September 20 [5be25ed6](https://github.com/eunomia-bpf/ebpfos/commit/5be25ed6989c05951609ce12a46209572f10b8cf) repaired a related loss after register-indexed arithmetic. The retired scan had tracked exact frame offsets; adding a scalar index discarded the frame relation. The patch kept frame identity with an unknown-offset marker, merged stored classes for that frame and added a caller/callee fixture expecting the later pointer load to be identified. This is a committed host-analysis control, not evidence here of its execution, stock admission or correct native object ownership. It illustrates why losing an exact offset need not erase the containing frame, and why that coarser fact alone must not grant a precise slot or pointer capability.

A separate September 18 diagnosis concerned pointer *class*, before frame identity. [93ccfe78](https://github.com/eunomia-bpf/ebpfos/blob/93ccfe787059ed3df58834dea811d92c1341328c/docs/implementation.md) blamed an absent callee argument binding on an object result spilled at R10−24 and reloaded into R1. The complete `bpf_must_pointer_registers_before` and its stack-pointer counterpart at that [source snapshot](https://github.com/eunomia-bpf/ebpfos/blob/93ccfe787059ed3df58834dea811d92c1341328c/tools/component-gen/target_upstream_jit_request.py) maintain register masks, intersect predecessor facts and clear a load's destination; neither retains stack-slot contents. That omission is real, but it is not evidence that the stock verifier loses exact pointer spills, or that every other search in the same packager lacked slot tracking. The earlier September 1 pointer-use search above was a different analysis.

[8a2e562e's full correction](https://github.com/eunomia-bpf/ebpfos/blob/8a2e562e6893c3d96964231e68d0980db0cac17b/docs/implementation.md) reports a temporary slot-aware implementation adding 39 argument bindings (730→769), removing none, yet still failing to establish this call's pointer fact. It was reverted; this documentation-only commit does not retain that temporary implementation or its measurement table. One predecessor stores NULL into R10−24 when R3 is zero, another stores the returned object pointer, and both reach the reload. A must-analysis correctly withholds an unconditional pointer binding. The record reports no KVM gate because no blocker changed; its 154/28 passing test totals remain attributed host results. Missing slot transfer and a genuine pointer-or-NULL join therefore require different explanations.

The later [c98c448c correction](https://github.com/eunomia-bpf/ebpfos/blob/c98c448c7dea71777c385f6cd753a2c44671a870/docs/implementation.md) also identifies packed component 16064 as kfree, with an inlined address conversion at body index 13 after the source guard at index 1. Treating it as a separate `__pa()` function had conflated source and packed boundaries. Its report of five accepted projections was later withdrawn for independent value reasoning, as the [verified/executed divergence lesson](verified-executed-program-divergence.md) records; recovery of a guard did not establish projection soundness.

## Root cause

The effect analysis’s stored register fact omitted frame origin, so reloading broke attribution of a callee write to the caller’s field. The separate September 18 register-mask analysis omitted slot contents, but extending it could not turn a pointer-or-NULL join into an unconditional pointer. Confusing these independent facts led to an ineffective repair proposal. [Slot diagnosis and correction](https://github.com/eunomia-bpf/ebpfos/blob/8a2e562e6893c3d96964231e68d0980db0cac17b/docs/implementation.md).

Inference from the intermediate filter: using the register number R10 as a proxy for stack storage lost a real caller-stack argument after a call boundary. Replacing that proxy with a stack-address class recovers the storage category, while exact field contents and owning-frame identity still require additional facts. It does not make every loaded word a pointer. [September 1 filter and transfer rules](https://github.com/eunomia-bpf/ebpfos/commit/f689a2dce54dd5e08c55e10d06ea109accbe2d35).

## Options and trade-offs

Keeping only pointer class is compact but loses ownership/location information. Following the complete origin and effect through source/IR spills and calls requires more analysis and can retain the correct value relation. Inserting a compensating bytecode cast changes admission without repairing the source effect and is excluded. P2/P4 require faithful C++ compilation; stock frame and lifetime restrictions remain real, and analysis cost is separate from runtime speed.

When exact displacement is unavailable, distinguish a retained frame origin from an established field extent. An unknown-offset write may affect multiple later loads, so a faithful compiler needs conservative effect propagation and separate bounds proof rather than the retired scan's compensating cast. [September 20 patch](https://github.com/eunomia-bpf/ebpfos/commit/5be25ed6989c05951609ce12a46209572f10b8cf).

A slot number is meaningful only in its owning frame; passing an exact caller-object view costs interprocedural analysis but does not transfer all caller facts into the callee's local frame. Discarding all escaped-slot facts is conservative and loses useful flow, while retaining them after an unknown callee can write would invent a value relation. Tracking complete source object origin and actual effects is more work and fits current LLVM lowering; the September host search measured no runtime benefit and supplies no new pointer authority. [September 1 call transfer](https://github.com/eunomia-bpf/ebpfos/commit/6d768e76a797e1a91a08886b0af92a4c3eb9814b), [design P2–P4](../../docs/design.md).

Keeping exact slot facts can avoid conservative false negatives at interprocedural-analysis cost; replacing intersection with union would grant a pointer fact to the NULL path. Preserving the source's dominating guard and complete value flow can justify a fact specifically at the conversion without claiming it at every function entry. Such a source fact still supplies no allocation identity, lifetime or permission to substitute zero. These inferred compiler options fit C++ LLVM analysis and unchanged stock checking, and the reported extra bindings measured no runtime gain. [Corrected NULL/pointer join](https://github.com/eunomia-bpf/ebpfos/blob/8a2e562e6893c3d96964231e68d0980db0cac17b/docs/implementation.md), [source/packed guard distinction](https://github.com/eunomia-bpf/ebpfos/blob/c98c448c7dea71777c385f6cd753a2c44671a870/docs/implementation.md), [Design P2–P4](../../docs/design.md).

A separate stack-address analysis can preserve original full-width fills with less work than complete interprocedural slot/effect tracking, but must not infer loaded-pointer contents from the base alone. A single-incoming forest makes propagation cheap; its selected topology is not the arbitrary Linux call closure, particularly where multiple callers or recursion remain. Complete C++ LLVM object/value-flow analysis costs more and preserves both the storage view and actual contents/effects under stock checking. Keeping an unknown fact prevents an unjustified classification; compensating casts or projected source edges are excluded today. No runtime speed or full admission comparison accompanies the intermediate repair. [Inspected scope](https://github.com/eunomia-bpf/ebpfos/commit/f689a2dce54dd5e08c55e10d06ea109accbe2d35), [current P2–P4 and Compilation](../../docs/design.md).

## Decision and rule location

[Design Compilation](../../docs/design.md) owns source/IR effect preservation; [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes the old packer and separate verifier analyses. This lesson records the missing analysis fact, not a new verifier rule.

## Notice it early

Pair a direct caller-frame reference with a spill/reload variant and compare producer stores, origin attribution and consumer reloads.

Include a same-offset callee-local slot as a negative control, partial overlapping writes, disjoint writes and a caller object passed to a writing callee. A positive search before the call does not justify retaining the same value after it. [Historical fixtures](https://github.com/eunomia-bpf/ebpfos/commit/6d768e76a797e1a91a08886b0af92a4c3eb9814b), [overlap control](https://github.com/eunomia-bpf/ebpfos/commit/1eec1d2a9c54d77d254311be0c3284f9f8fc7fbc).

Test a stack-object address moved into a non-R10 callee register separately from a pointer word loaded through it. Include a scalar alternative at a join and clobber of the base, then vary slot contents without changing that base. The first two negatives are retained host assertions; varying the loaded contents and testing the full source closure are proposed controls, not executed historical results. [Intermediate fixture](https://github.com/eunomia-bpf/ebpfos/blob/f689a2dce54dd5e08c55e10d06ea109accbe2d35/tests/target-upstream-jit-request/test_pointer_provenance.py).

## Related lessons

[dropped out parameter effects](dropped-out-parameter-effects.md), [pointer roundtrip origin](pointer-roundtrip-origin.md), [bpf call abi](bpf-call-abi.md).

For a missing call-argument fact, include both an all-pointer spill/reload and a join where one predecessor stores NULL. Inspect each predecessor and the callee's guard before changing a must-analysis. Count added facts separately from the named blocker's removal; 39 extra bindings did not close this one. These are suggested controls, not executions by this workstream. [Dated correction](https://github.com/eunomia-bpf/ebpfos/blob/8a2e562e6893c3d96964231e68d0980db0cac17b/docs/implementation.md).

## A returning-step record pointer became a scalar, 2026-10-11

The [bitmap search cut](../experiments/proto/archive/loops/bitmap-search-verified-steps/analysis.md)
retains a current LLVM-level instance in
`results/proto-bitmap-search-verified-steps-20261011-03/`: its adapter derives
an interior pointer from the verified record argument, then the generic cut
spills it into an integer field. Its reload cannot be dereferenced; the stock
verifier refuses `R2 invalid mem access 'scalar'` after 21 instructions.
Using the record argument directly for the encoded-address tail avoids that
spill in the fixture. The final `-05` primitive/group verify independently
and match 2,456 native results and read sequences with a 168-byte record.
This adapter repair implements no arbitrary typed pointer storage or lifetime
rule. Pure record-relative addresses can be reconstructed from a retained
typed argument; genuine source pointers still need their actual type, bounds
and lifetime. No compensating cast or verifier analysis change is used.

The [printk retry prototype](../experiments/proto/archive/loops/printk-sequence-verified-steps/analysis.md)
adds the same distinction for real local descriptor storage. Its `-04` source
observer mistakenly instruments the adapter's input-address slot through the
record pointer, then passes that typed pointer to a scalar helper. Both offered
loads reject; no BPF entry executes. Excluding record-relative adapter loads
repairs this refusal. The cut also recomputes constant local-storage addresses
from the typed record argument, retaining the bounded copy's SSA index.
The reported 112-byte record includes those local objects and spill slots;
the actual BTF extent excludes the larger diagnostic reserve. This is fixture
record access, not a proof for source pointer fields or arbitrary local layouts.

The [radix returning cut](../experiments/proto/archive/loops/radix-lookup-verified-steps/analysis.md)
places the two caller output cells after the generic spill extent and derives
their addresses at each use from the typed record argument. All 640 native/JIT
comparisons preserve parent/slot outputs and their source store order; all
33,228 pending returns leave them untouched. The 248-byte extent includes
those cells. This reuses the record-relative address choice without granting
type or lifetime to the source tree pointers stored as values in those cells.

The [ordinary XArray load](../experiments/proto/archive/loops/xas-load-verified-steps/analysis.md)
uses the same choice for all constant cursor-field addresses. Its actual
56-byte cursor follows 192 bytes of adapter/spill fields; every access is
reconstructed from the checked 248-byte record rather than an integer spill.
All 2,556 native/JIT comparisons retain the cursor's byte stores and padding,
as well as exact source read/write order. Typed local cursor access remains
distinct from authority and lifetime for tree pointers loaded from its fields.
