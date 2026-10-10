# Regenerating a shared index removed concurrent lessons

A complete rewrite of a shared document can erase another lane's committed entries even when Git reports no merge conflict. The lesson files survive, but the index stops representing the repository's work.

## What happened

On 2026-10-10 this lessons lane regenerated `docs/lessons.md` from a scratch catalog. [275a028c](https://github.com/eunomia-bpf/ebpfos/commit/275a028c) removed the four historical entries just added by [7d987697](https://github.com/eunomia-bpf/ebpfos/commit/7d987697): callback closure, substituted addresses, verified/executed program divergence and concurrent JIT retirement. The subsequent working-tree audit found those files unindexed, along with the unread-timer lesson. Concurrent arena/BTF additions also appeared twice. [a357a0b2](https://github.com/eunomia-bpf/ebpfos/commit/a357a0b2) restored the missing entries and removed duplicate lines. The operator then required individual index edits and removal of the helper; the scratch index writer was deleted. No lesson source file was lost.

## Root cause

The scratch catalog lagged the live document. Replacing the file treated that private snapshot as authoritative and could both drop committed additions and duplicate insertions made concurrently. Rechecking Git status exposed changes but did not merge document contents.

## Options and trade-offs

A full rewrite conveniently imposes ordering, but hides unrelated removals and violates the requested hand-maintained documentation workflow. Serializing every documentation lane would avoid some races at the cost of useful concurrency. Individual line edits against the live index take more care and make each insertion reviewable; they preserve unrelated entries without a second source of truth. Read-only checks can find duplicate links and committed files missing from the index. This has documentation effort only: it changes neither Linux semantics, stock admission nor runtime performance, and preserves the evidence needed to assess [Design P2–P6](../design.md).

## Decision and rule location

The index is edited by individual line patches and the regeneration helper is removed. Shared-checkout ownership and explicit-path commits remain in [AGENTS.md](../../AGENTS.md); this lesson explains the observed failure rather than adding another workflow rule.

## Notice it early

Read the live diff before staging: a small addition should not remove another lesson. Compare unique index links against lesson files committed at the chosen review boundary, and preserve later additions while checking that boundary.

## Related lessons

[Shared checkout commits](shared-checkout-commits.md), [archive relocation](archive-relocation.md), [stale output files](stale-output-files.md).
