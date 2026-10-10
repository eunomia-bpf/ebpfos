# Inherited execution did not make the child the policy owner

A child can execute inherited policy while still lacking ownership of the policy registry it tries to configure.

## What happened

On 2026-08-01 [021c016b](https://github.com/eunomia-bpf/ebpfos/commit/021c016b) records a KVM semantic-continuation setup failing before all S01–S16 cases. The controller configured the child’s exact parent before loading policy and planned attachment at the root. Raw: `results/experiments/semantic-continuation-preflight/20260801T130000Z-semantic-preflight-v2`.

## Root cause

The exact-parent API required the current cgroup to own its attached policy; inherited execution and matching map keys did not provide that ownership.

## Options and trade-offs

Attaching directly to the child before registering scope gave one explicit owner at small setup cost. Root attachment would require registering with the actual root owner and preserving isolation. Removing the ownership check would change Linux semantics. This historical lesson supports P5’s explicit effect ownership, without authorizing a native product runtime or changing stock verification.

## Decision and rule location

The historical setup uses attach-before-scope and records each operation. [Design Safety](../design.md) owns current effect-ledger ownership.

## Notice it early

Distinguish execution scope, registry owner and registration order; record each setup failure instead of collapsing everything to EIO.

## Related lessons

[effect ledger retirement](effect-ledger-retirement.md), [namei ownership boundary](namei-ownership-boundary.md).
