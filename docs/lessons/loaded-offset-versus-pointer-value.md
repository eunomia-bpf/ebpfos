# A loaded numeric offset was mistaken for a pointer value

A value can contribute to a later memory address without itself being a pointer. The old request packer treated a loaded integer offset as a pointer-load candidate because its value eventually reached a dereference. The September 3 repair distinguished adding an independently known pointer base from dereferencing the loaded word as a pointer. This is a source-analysis correction, not evidence that the resulting pointer is accepted by the stock verifier. [Repair and fixture](https://github.com/eunomia-bpf/ebpfos/commit/43307bee862004bbe6e95a904d473d3a384363e1).

## What happened

On 2026-09-03 [43307bee](https://github.com/eunomia-bpf/ebpfos/commit/43307bee862004bbe6e95a904d473d3a384363e1) added a bytecode fixture that loads a 64-bit value into r6, loads a separate pointer base into r1, adds r1 to r6 and reads through the sum. Both the ordinary downstream-dereference search and its known-pointer-addition mode return true for this fixture. The latter result means the loaded value joins an independently established base before the access; it does not mean the original word was a pointer. The packer now requires the ordinary search to succeed and the known-pointer-addition search to fail before adding the non-stack load to its pointer candidates. [Committed test](https://github.com/eunomia-bpf/ebpfos/blob/43307bee862004bbe6e95a904d473d3a384363e1/tests/target-upstream-jit-request/test_pointer_provenance.py), [packer](https://github.com/eunomia-bpf/ebpfos/blob/43307bee862004bbe6e95a904d473d3a384363e1/tools/component-gen/target_upstream_jit_request.py).

The helper follows aliases, stack spills, calls and successor instructions. In its specialized mode, a direct access through the tracked value does not establish an offset case; an ADD64_REG with exactly one tracked operand and a known-pointer other operand does, when the sum is subsequently dereferenced. The retained patch supplies the classification fixture and condition change, but names no KVM result, verifier rejection, affected Linux function or performance measurement. These limits prevent attributing an observed execution failure to this commit. [Helper and repair](https://github.com/eunomia-bpf/ebpfos/blob/43307bee862004bbe6e95a904d473d3a384363e1/tools/component-gen/target_upstream_jit_request.py), [commit](https://github.com/eunomia-bpf/ebpfos/commit/43307bee862004bbe6e95a904d473d3a384363e1).

## Root cause

The candidate predicate used eventual address dependence as evidence of pointer identity. The inspected fixture shows why those are different: the independent base supplies the pointer, while the loaded word supplies a displacement. Inference: confusing these roles can request pointer treatment for numeric Linux data and change its value semantics; that consequence is not a retained guest observation. [Predicate and fixture](https://github.com/eunomia-bpf/ebpfos/commit/43307bee862004bbe6e95a904d473d3a384363e1).

## Options and trade-offs

Treating every address-contributing load as a pointer is simple but does not preserve integer arithmetic or establish stock pointer authority. Treating all loaded words as integers keeps their bits but cannot justify a real pointer-chain dereference. The historical repair added a known-base discriminator to the existing bytecode analysis: modest extra analysis, no recorded runtime cost, and only the scope exercised by its retained fixture. Its source does not prove that every ambiguous join or alias is classified correctly. Today's compiler can carry the pointer base and scalar displacement separately through LLVM lowering, with bounds and origin obligations on the resulting address; this requires more analysis and a stock-admissible representation while preserving Linux's arithmetic. [Historical implementation](https://github.com/eunomia-bpf/ebpfos/blob/43307bee862004bbe6e95a904d473d3a384363e1/tools/component-gen/target_upstream_jit_request.py), [design P2/P3/P4/P6](../design.md).

## Decision and rule location

The historical candidate filter was repaired; that Python bytecode packaging route is retired. The lasting requirement is to preserve source values and distinguish integer offsets, pointer bases and loaded pointees in generic compiler rules. [Design verification and semantic equality](../design.md) governs the current LLVM compiler; [AGENTS.md](../../AGENTS.md) forbids bytecode repairs that hide structure from the verifier. General loaded-pointer authority remains a separate open problem in [Memory bytes did not retain pointer provenance](loaded-pointer-is-scalar.md).

## Notice it early

When a loaded value eventually reaches an access, inspect where the pointer base enters the expression. Use paired source cases for a numeric offset plus an established base and for a directly dereferenced loaded pointer, including spilled and joined forms; then inspect emitted value classes rather than assuming either case has stock admission. These are suggested controls, not newly executed tests. [Historical offset fixture](https://github.com/eunomia-bpf/ebpfos/blob/43307bee862004bbe6e95a904d473d3a384363e1/tests/target-upstream-jit-request/test_pointer_provenance.py), [current verification obligations](../design.md).

## Current LLVM alignment case

The October 10 compiler had the same distinction wrong in `memchr_inv`:
`ptrtoint`, `trunc i32`, alignment arithmetic and `zext` end at a GEP index,
while the original input supplies the base. Reusing the existing independent-base
numeric terminal lets that closed read graph use the argument-word ABI.
The [scoped report and CSV](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.md)
record 4,096 separate KVM pairs without differences, but the Linux body still
hits the unchanged instruction limit. Clearing its prototype failure does not
establish admission. The null-GEP exclusion uses literal LLVM IR: Clang 18
folded the C version into an existing full-width mask/inttoptr representation,
so checking that C spelling alone tested a different operation.
