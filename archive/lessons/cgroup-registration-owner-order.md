# Inherited execution did not make the child the policy owner

A child can execute inherited policy while still lacking ownership of the policy registry it tries to configure.

## What happened

On 2026-08-01 [021c016b](https://github.com/eunomia-bpf/ebpfos/commit/021c016b) records a KVM semantic-continuation setup failing before all S01–S16 cases. The controller configured the child’s exact parent before loading policy and planned attachment at the root. Raw: `results/experiments/semantic-continuation-preflight/20260801T130000Z-semantic-preflight-v2`.

The earlier July 27 [global-parent implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-implementation.md) found a detach/scope-update ownership race in the debugfs update path. The repair held cgroup_mutex before scope_mutex and revalidated that the cgroup still directly owned the attachment while updating scope. This was a source-review hazard, not an executed detach race or memory-corruption result. Registering at the right owner is insufficient if that ownership can disappear between checking it and publishing the registration; serializing with the actual detach owner costs locking work while preserving the lifecycle.

The August 2 [W5 attempt-6b attribution repair](https://github.com/eunomia-bpf/ebpfos/blob/b0ac416d/docs/tmp/2026-08-02-w5-attempt-6b-result-and-policy-attribution.md) records the same ownership/order mistake in a second runner: exact-parent scope was configured before attach and cleared after detach. Its real guest completed PathTranslator but failed aggregate policy setup before the namei application. Review identified the attach-before-configure requirement; repair also tracked each partially created resource, cleared scope before detach, and rejected EEXIST rather than taking ownership of a pre-existing cgroup. Raw: results/experiments/checkpoint-restore-preflight/20260802T104300Z-w5-attempt06b/. No completed paired result followed from this repair record alone.

## Root cause

The exact-parent API required the current cgroup to own its attached policy; inherited execution and matching map keys did not provide that ownership.

## Options and trade-offs

Attaching directly to the child before registering scope gave one explicit owner at small setup cost. Root attachment would require registering with the actual root owner and preserving isolation. Removing the ownership check would change Linux semantics. This historical lesson supports P5’s explicit effect ownership, without authorizing a native product runtime or changing stock verification.

## Decision and rule location

The historical setup uses attach-before-scope and records each operation. [Design Safety](../../docs/design.md) owns current effect-ledger ownership.

## Notice it early

Distinguish execution scope, registry owner and registration order; record each setup failure instead of collapsing everything to EIO.

## Related lessons

[effect ledger retirement](effect-ledger-retirement.md), [namei ownership boundary](namei-ownership-boundary.md).
