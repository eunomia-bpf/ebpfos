# Changing the loop API did not establish the length bound

A callback loop does not turn an unconstrained memory length into a valid finite extent. Its verifier behavior depends on the actual scalar range and call state.

## What happened

On 2026-09-18 [commit 6a7cd466](https://github.com/eunomia-bpf/ebpfos/commit/6a7cd466) tried bpf_loop for canonical memset and [commit 328e783c](https://github.com/eunomia-bpf/ebpfos/commit/328e783c) reverted it. The 09-19 source audit [commit 9eeab7cd](https://github.com/eunomia-bpf/ebpfos/commit/9eeab7cd) identified R1 umax=0xffffffff and callback-depth expansion in the then-pinned verifier, plus the R4-zero condition for inlining. This is a contemporary source diagnosis for that kernel, not a fresh stock load or a universal assertion about all bpf_loop versions.

## Root cause

The attempted change altered loop syntax while leaving the length relation unresolved, according to the source audit.

## Options and trade-offs

Clamping length lowers proof work but can omit Linux writes. A helper substitution can be useful when its precise contract applies, but does not supply missing range facts. Proving the source length against the destination and retaining all effects costs analysis effort; it fits current P2–P4 and unchanged verifier semantics. No speed measurement accompanied this attempt.

## Decision and rule location

[AGENTS.md safety invariant](../../AGENTS.md) and [design Compilation/P4](../design.md) require faithful LLVM compilation and unchanged stock verification. The private successor route is retired; this record does not authorize restoring its packer or placement service.

## Notice it early

Inspect the verifier range at the loop entry and the destination extent before changing loop constructs. Compare complete written bytes and error behavior, not just admission.
