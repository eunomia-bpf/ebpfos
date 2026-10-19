# Regenerating a shared index removed concurrent lessons

A complete rewrite of a shared document can erase another lane's committed entries even when Git reports no merge conflict. The lesson files survive, but the index stops representing the repository's work.

Hand editing also [duplicated already indexed targets](#manual-index-duplicate-insertion).
These are two failure modes of maintaining the same shared catalog: read the
live document, search the exact target and change its single entry. Keep
missing-target and duplicate-occurrence checks distinct. Both original
records below retain their evidence and design choices.

## What happened

On 2026-10-10 this lessons lane regenerated `docs/lessons.md` from a scratch catalog. [275a028c](https://github.com/eunomia-bpf/ebpfos/commit/275a028c) removed the four historical entries just added by [7d987697](https://github.com/eunomia-bpf/ebpfos/commit/7d987697): callback closure, substituted addresses, verified/executed program divergence and concurrent JIT retirement. The subsequent working-tree audit found those files unindexed, along with the unread-timer lesson. Concurrent arena/BTF additions also appeared twice. [a357a0b2](https://github.com/eunomia-bpf/ebpfos/commit/a357a0b2) restored the missing entries and removed duplicate lines. The operator then required individual index edits and removal of the helper; the scratch index writer was deleted. No lesson source file was lost.

The October 11 [incremental replay publication control and CSV](../history/wk-runs/wk-replay-publication-20261011T0506.md) reproduce the same stale-document failure in WK's timing publisher. It captured the canonical page before a long replay, then dropped loss/image annotations published during that replay. Reading the current page at publication retains those annotations and the canonical counts; the captured page remains a fallback when absent. The replay's own raw count page stays separate. The before/after host control and 154 host tests establish reporting behavior only, with no new KVM verdict or latency measurement. The already running controller had imported the old publisher, so its final publication still needs reconciliation; later controller boundaries adopt the repair. Raw: `results/wk-replay-publication-20261011T0506/`.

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


## manual-index-duplicate-insertion

### Manual additions duplicated existing lesson links

Editing an index by hand preserves neighboring entries, but does not prevent adding a second line for an already indexed file. Checking only the file's existence and the new patch misses that overlap; the exact link target must be checked before insertion.

#### What happened

On 2026-10-10 this lessons continuation added links for scalar muxes in [239a437f](https://github.com/eunomia-bpf/ebpfos/commit/239a437f) and mixed snapshot headers in [c8d5c44a](https://github.com/eunomia-bpf/ebpfos/commit/c8d5c44a). Both files already had lines in [the source-boundary index](https://github.com/eunomia-bpf/ebpfos/blob/83659f1e/docs/lessons.md). The documentation validator rejected two duplicate targets. Literal edits removed the added duplicates and combined the useful summaries into the existing lines. No index regeneration or deletion of another lesson was used.

`results/lessons-effects-and-context-review-20261010/` retains the compressed inventory and documentation checks, cited by [the continuation analysis and CSV](../history/2026-10-10-lessons-effects-and-context-followup.md). This is a documentation error and correction, not compiler or guest execution.

On 2026-10-10 [1f97c558e](https://github.com/eunomia-bpf/ebpfos/commit/1f97c558e6)
added another extraction-range link even though
[439f16f41's source index](https://github.com/eunomia-bpf/ebpfos/blob/439f16f410a4bfacbbcccaa6517dda4b5a8d11cb/docs/lessons.md)
already contained that exact target. The continuation's uniqueness check
refused the duplicate. Literal removal preserves the producer's original
summary, and [the review analysis/CSV](../history/2026-10-10-lessons-extraction-and-state-followup.md)
cites `results/lessons-extraction-and-state-review-20261010/`, retaining the
failed check and actual blame evidence. No generator or foreign-line overwrite
is used. An index-only membership set can hide multiplicity; count exact
occurrences before treating a target as absent or uniquely indexed.

#### Root cause

The continuation assumed that newly encountered lesson files were unindexed without searching their exact targets. The frozen index establishes that the lines already existed; concurrent work was not the cause of these two duplicates.

#### Options and trade-offs

Regenerating the index risks the separate observed loss of other lanes' entries and violates the operator's direction. Literal target search plus a single-line edit preserves neighboring work with small review effort. Appending first and relying on final checks caught this mistake but added a failed check and cleanup. These choices affect documentation effort and clarity; Linux semantics, stock verification and runtime performance are unchanged. Accurate distinct evidence records fit [Design Measurement](../design.md).

#### Decision and rule location

The index retains one line per target and remains manually edited. [AGENTS.md Git workflow](../../AGENTS.md) owns explicit paths and preservation of shared work; [the index](../lessons.md) records the operator's manual-edit direction. No product gate or duplicated architecture rule is added.

#### Notice it early

Search the exact `lessons/<slug>.md` target before adding a line. If it exists, change that line; verify uniqueness against the actual index after the edit. A new file found during history review may already have been indexed.

#### Related lessons

[Index regeneration lost entries](shared-document-rewrite-lost-entries.md), [competing current claims](competing-current-claim-documents.md), [shared build races](shared-build-output-races.md).

The P lane update in `927ef425c` retained the old Oracle cell when forming its row prefix, then appended the replacement, giving five cells under a four-column header. The next readback caught it; removing only the old cell restores the four-column row and preserves the current handoff. Evidence is the committed before/after `docs/implementation.md` diff. Count cells against the actual header before publishing a shared table edit; a one-line Git diff alone does not catch a duplicated cell.

The [October19 published-cost intake](../../experiments/eval/usefulness-main/intake_costs.py) had the same loss risk within one CSV cell: rebuilding everything after its cost marker would discard the later Git ordinary-loop result. Inspection catches this before the refresh. Replacing only the recognized cost clause preserves that suffix while updating the committed U cohort to217/279 body comparisons. [Three repeated output readbacks](../../experiments/eval/usefulness-main/overhead-intake-readback.csv) are byte-identical at fixed source40c13eaa4 and explicitly retain the Git clause, with zero compiler/KVM calls. Idempotence alone would not catch a consistently erased suffix; the retained application clause is checked too.
