# A missing producer write looked like a pointer-verifier failure

A downstream scalar-pointer rejection can originate in an earlier compiler transformation that omitted an out-parameter write. Repairing the consumer’s pointer classification would not restore the missing Linux effect.

## What happened

On 2026-09-20 [232d79b1](https://github.com/eunomia-bpf/ebpfos/commit/232d79b1) traces the successor’s instruction-713 scalar rejection to transformed `path_lookupat`: it wrote `nameidata` but not the caller’s output path. The caller’s `path.mnt` stayed zero while `path.dentry` was a live arena pointer. A paired LLVM fixture differed in field-0 store presence while the consuming provider’s BPF body was byte-identical. The commit reports thirteen host repro tests passing, not a repaired full KVM launch.

The [successor retrospective](../history/successor-retrospective.md) describes this retired route’s limitations. This lane inspected the retained commit and did not execute its fixture.

The initial producer diagnosis was narrowed on 2026-09-20. [c12c50c9](https://github.com/eunomia-bpf/ebpfos/commit/c12c50c9) found the real source path_lookupat memcpy present on the success path, correcting the impression that Linux omitted it. [077c9def](https://github.com/eunomia-bpf/ebpfos/commit/077c9def) traced the missing field to forest-root promotion: calls from path_init to nd_jump_root and then set_root became ktime helper stubs. Its request census contained 5,610 stubs and 4,155 real calls. The root cause was severed producer effects in packing, not a missing Linux write; present-day P2/P4 forbids restoring this structure-hiding approach.

[307f52ba](https://github.com/eunomia-bpf/ebpfos/commit/307f52ba8ddb24e298afe30ee8230b86bd5f351d), also on September 20, retained prerequisites of aggregate output writes. The old packer followed direct LLVM calls from recorded output producers through recorded aggregate-copy writers, then excluded their BPF call edges from the choices it could discard to meet frame depth. Its host fixture checks a two-edge source call map and whether a pointer result is overwritten before use; it does not demonstrate the full output path admitted and ran. Keeping an unused return separate from a required write mattered: result liveness alone cannot establish that a call has no effects. [Committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/307f52ba8ddb24e298afe30ee8230b86bd5f351d/tests/target-upstream-jit-request/test_source_write_prerequisites.py).

On 2026-09-24 [67704813](https://github.com/eunomia-bpf/ebpfos/commit/67704813084699d66f0eb5fa95fda4371f870230) removed another blanket cut: pointer-returning callees classified as arena-owned had been removed from the preserved call set even when their real BPF bodies were available. The deleted comment explicitly preferred a scalar arena-word model when the actual loaded/global result would reject. The repair kept real pointer producers and consumers in one verifier unit, subject to the old packer's concrete frame-overflow cuts. Its fixture added `loader` to the pointer-function set; the patch names no passing full KVM rerun. That scope still falls short of today's requirement to compile and verify the complete executed closure.

## Root cause

The transformed producer omitted a real source effect; later packing rules also replaced available pointer-producing bodies with descriptions of their results. [Prerequisite repair](https://github.com/eunomia-bpf/ebpfos/commit/307f52ba8ddb24e298afe30ee8230b86bd5f351d), [real-body repair](https://github.com/eunomia-bpf/ebpfos/commit/67704813084699d66f0eb5fa95fda4371f870230). The consumer correctly encountered a zero field, so the rejection was not evidence of a stock LLVM or verifier defect.

## Options and trade-offs

Retagging or synthesizing a pointer at the consumer is easy but invents an unwritten value and violates Linux semantics. Preserving the actual producer stores and their ordering requires source/IR effect analysis; the downstream consumer then faces its real stock-verifier obligations. Paired producer fixtures isolate this cause cheaply, but only full compiled closure and KVM execution can validate the Linux path. P2/P4 require faithful generic passes, without resurrecting the bytecode packer.

Keeping real writes and their prerequisite calls increases retained code and call depth, so it can expose the stock frame or pointer limits that a projection concealed. Replacing them with time-helper or scalar-result models is cheap but checks different behavior; an unused return never licenses losing the call's writes. Compiling a faithful closure with valid typed interfaces needs more compiler work and may require different source-preserving code organization. The September repairs report no runtime performance gain and do not authorize the retired packer or stronger project-specific admission rules. [Source prerequisite and call repairs](https://github.com/eunomia-bpf/ebpfos/commit/307f52ba8ddb24e298afe30ee8230b86bd5f351d), [real producer retention](https://github.com/eunomia-bpf/ebpfos/commit/67704813084699d66f0eb5fa95fda4371f870230), [Compilation/Verification](../design.md).

## Decision and rule location

[Design P2/P4](../design.md) owns faithful source effects; [AGENTS.md](../../AGENTS.md) forbids bytecode changes hiding structure and honest failures must distinguish transformation defects from verifier limits.

## Notice it early

Trace a rejected pointer field back to its last real producer store. Compare adjacent fields and producer variants before adding a pointer contract. Check every retained source call needed to initialize an output, including callees with discarded return values; confirm that the admitted body includes those effects instead of a projected result.

## Related lessons

[optimizer attributes effects](optimizer-attributes-effects.md), [shared state extraction](shared-state-extraction.md), [caller frame origin through spills](caller-frame-origin-through-spills.md).
