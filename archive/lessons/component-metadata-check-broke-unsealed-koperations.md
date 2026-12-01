# Component metadata checks rejected ordinary KOperation loads

A check required by one component-admission mode can reject an otherwise supported operation if it is imposed on every program. Historical unsealed KOperation descriptors predated component capability/effect metadata, so making those fields universally nonzero changed their load contract. [Correction](https://github.com/eunomia-bpf/ebpfos-linux/commit/d788e92f30f657cf61af55f2f60e716982fa0540).

## What happened

The August 22 [payload-requirements patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/8b1a8775cc39d860ced4ff466ea61471eae6e684) collected requirements before expanding any KOperation proof and returned EPROTO for zero capability/effect masks or a zero semantic record. On 2026-08-23 [d788e92f](https://github.com/eunomia-bpf/ebpfos-linux/commit/d788e92f30f657cf61af55f2f60e716982fa0540), pinned by [75ca5307](https://github.com/eunomia-bpf/ebpfos/commit/75ca5307a3d8286ff2e2c1c603a55c45dda1b14b), restricted that nonzero requirement to `ebpfos_component` programs. Its comment distinguishes ordinary verifier/JIT operations from admission of a sealed component through the old root.

The complete patch's KUnit case supplies the same unbound metadata descriptor in both modes: component mode expects EPROTO; ordinary mode expects success and retains the other descriptor's masks. A missing actual descriptor still rejects with EACCES, and payload decoding remains required. This is source/test evidence for a compatibility repair, not a recovered guest run, a measured successful privileged operation or a reported pre-fix syscall result. Neither small pin commit identifies raw for this regression. [Correction and paired source control](https://github.com/eunomia-bpf/ebpfos-linux/commit/d788e92f30f657cf61af55f2f60e716982fa0540).

## Root cause

Inference from the two adjacent patches: component-authority completeness and ordinary operation validity were checked by one shared function without retaining the program's admission-mode distinction. Moving that function earlier into every proof-expansion path exposed older descriptors to a new component-only precondition. [Introduction](https://github.com/eunomia-bpf/ebpfos-linux/commit/8b1a8775cc39d860ced4ff466ea61471eae6e684), [repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/d788e92f30f657cf61af55f2f60e716982fa0540).

## Options and trade-offs

Backfilling every ordinary descriptor's component metadata imposes migration effort and can invent an authority contract its user never selected. Restricting that check to the mode needing it preserves existing ordinary behavior while retaining component admission checks, at one explicit mode condition. Removing the completeness check in both modes would discard the old component safety property; fabricating nonzero fields would hide missing meaning. Today's stock-verifier operation contracts still require the real opcode/proof semantics and do not inherit this retired signing policy. No budget increase, Linux semantic relaxation or performance result follows. [Mode-specific condition and controls](https://github.com/eunomia-bpf/ebpfos-linux/commit/d788e92f30f657cf61af55f2f60e716982fa0540).

## Decision and rule location

The August implementation kept the nonzero metadata requirement only for its sealed component mode. Today's [Design Verification and KOperations](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own static safety and the permitted substrate; they do not retain the old signing/admission control plane. The historical [zero-C document](https://github.com/eunomia-bpf/ebpfos/blob/75ca5307a3d8286ff2e2c1c603a55c45dda1b14b/docs/zero-c-architecture.md) describes a different migration architecture and is evidence of that time's intent, not current permission to restore it.

## Notice it early

For a shared validation function, test the same input in every supported admission mode before moving a new precondition earlier. Require the modes' actual safety properties and preserve the original descriptor/payload failures. The paired mode test targets this concrete source regression; it is not a reason to add an unrelated provenance gate. [Existing KUnit control](https://github.com/eunomia-bpf/ebpfos-linux/commit/d788e92f30f657cf61af55f2f60e716982fa0540).
