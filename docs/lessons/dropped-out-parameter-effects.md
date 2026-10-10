# A missing producer write looked like a pointer-verifier failure

A downstream scalar-pointer rejection can originate in an earlier compiler transformation that omitted an out-parameter write. Repairing the consumer’s pointer classification would not restore the missing Linux effect.

## What happened

On 2026-09-20 [232d79b1](https://github.com/eunomia-bpf/ebpfos/commit/232d79b1) traces the successor’s instruction-713 scalar rejection to transformed `path_lookupat`: it wrote `nameidata` but not the caller’s output path. The caller’s `path.mnt` stayed zero while `path.dentry` was a live arena pointer. A paired LLVM fixture differed in field-0 store presence while the consuming provider’s BPF body was byte-identical. The commit reports thirteen host repro tests passing, not a repaired full KVM launch.

The [successor retrospective](../history/successor-retrospective.md) describes this retired route’s limitations. This lane inspected the retained commit and did not execute its fixture.

The initial producer diagnosis was narrowed on 2026-09-20. [c12c50c9](https://github.com/eunomia-bpf/ebpfos/commit/c12c50c9) found the real source path_lookupat memcpy present on the success path, correcting the impression that Linux omitted it. [077c9def](https://github.com/eunomia-bpf/ebpfos/commit/077c9def) traced the missing field to forest-root promotion: calls from path_init to nd_jump_root and then set_root became ktime helper stubs. Its request census contained 5,610 stubs and 4,155 real calls. The root cause was severed producer effects in packing, not a missing Linux write; present-day P2/P4 forbids restoring this structure-hiding approach.

## Root cause

The transformed producer omitted a real source effect. The consumer correctly encountered a zero field, so the rejection was not evidence of a stock LLVM or verifier defect.

## Options and trade-offs

Retagging or synthesizing a pointer at the consumer is easy but invents an unwritten value and violates Linux semantics. Preserving the actual producer stores and their ordering requires source/IR effect analysis; the downstream consumer then faces its real stock-verifier obligations. Paired producer fixtures isolate this cause cheaply, but only full compiled closure and KVM execution can validate the Linux path. P2/P4 require faithful generic passes, without resurrecting the bytecode packer.

## Decision and rule location

[Design P2/P4](../design.md) owns faithful source effects; [AGENTS.md](../../AGENTS.md) forbids bytecode changes hiding structure and honest failures must distinguish transformation defects from verifier limits.

## Notice it early

Trace a rejected pointer field back to its last real producer store. Compare adjacent fields and producer variants before adding a pointer contract.

## Related lessons

[optimizer attributes effects](optimizer-attributes-effects.md), [shared state extraction](shared-state-extraction.md), [caller frame origin through spills](caller-frame-origin-through-spills.md).
