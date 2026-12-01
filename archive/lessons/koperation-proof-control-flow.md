# A KOperation proof lacked a closed control-flow region

A verifier-visible simulation cannot justify replacing a region with one machine operation if its branches escape that region or outside branches enter after its payload instruction. Verifying the surrounding program does not by itself establish that local replacement contract. [Complete repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a).

## What happened

On 2026-08-21 kernel [79cfe344](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a) added explicit proof-region branch bounds and single-entry validation before proof expansion. It rejects indirect jumps, forward/backward targets outside the proof and program jumps to a KOperation call that bypass its preceding payload instruction. Branches to that payload instruction remain allowed. The previous validator already rejected calls, exits, sidecars and pseudo immediates inside the proof, but did not bound its ordinary branch targets. This is a source defect and repair; no successfully admitted pre-fix exploit is claimed.

Parent [3b28f260](https://github.com/eunomia-bpf/ebpfos/commit/3b28f2608401027d0b965970961722a625d0e40c) adds three load mutants: proof targets 0→2 and 0→−1 outside two-instruction regions, and an outer branch to the call after its sidecar. The [whole C fixture](https://github.com/eunomia-bpf/ebpfos/blob/3b28f2608401027d0b965970961722a625d0e40c/cmd/ebpfos-koperation-test.c) requires EINVAL, the specific diagnostic and unchanged low-32-bit test-run observations of the emitter-attempt counter. Kernel KUnit source separately accepts legal boundary targets and entry at the sidecar. The runner now requires its CFG marker on stamped test kernels. The inspected commits retain source and expected markers, but identify no independently recovered raw CFG run here. These fixtures concern a modified historical kernel, not today's unchanged stock-verifier result. [Kernel tests and validator](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a), [parent fixture/runner changes](https://github.com/eunomia-bpf/ebpfos/commit/3b28f2608401027d0b965970961722a625d0e40c).

## Root cause

Inference from the old/new validator: checking which instruction kinds occur did not check where they can transfer control. The canonical payload/call pair and its expanded simulation were treated as replaceable without proving their entry and exit boundaries. The proof and emitted instruction could consequently have different reachable control flow. [Complete patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a).

## Options and trade-offs

Rejecting every branch in a proof simplifies correspondence but excludes useful finite simulations. Allowing internal branches with explicit target bounds and entry at the pair start preserves those simulations at compiler/validator effort; ordinary verifier checking must still establish safety and termination. Allowing arbitrary cross-region edges would require a larger equivalence argument covering those edges, and loses the cheap local replacement contract. None changes a verifier budget or supplies a speed measurement. These checks protect an actual source correspondence gap, not a generic identity ritual. [Repair and boundary tests](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a).

## Decision and rule location

The historical code chose bounded internal proof branches and one pair entry. Today's [Design P1/P3/P4](../../docs/design.md) requires single-instruction KOperations with a per-operation correspondence argument and stock admission; [CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits private verifier machinery or hiding program structure. The August [design](https://github.com/eunomia-bpf/ebpfos/blob/3b28f2608401027d0b965970961722a625d0e40c/docs/design.md) allowed self-eliminating native migration scaffolding; that retired architecture is not reinstated by documenting its validator repair.

## Notice it early

Inspect the proof's exact branch targets and every incoming program edge before replacing the region. Use the existing escape and bypass mutants alongside legal boundary controls, observing rejection before emission. Require retained guest evidence before calling those source assertions executed. [Whole fixture](https://github.com/eunomia-bpf/ebpfos/blob/3b28f2608401027d0b965970961722a625d0e40c/cmd/ebpfos-koperation-test.c), [kernel boundary tests](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a).
