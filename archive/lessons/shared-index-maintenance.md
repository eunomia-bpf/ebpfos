# Shared index maintenance

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [AGENTS.md](../../AGENTS.md). The [lesson index](../../archive/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="shared-document-rewrite-lost-entries"></a>
<a id="shared-document-rewrite-lost-entries--regenerating-a-shared-index-removed-concurrent-lessons"></a>
# Regenerating a shared index removed concurrent lessons

A complete rewrite of a shared document can erase another lane's committed entries even when Git reports no merge conflict. The lesson files survive, but the index stops representing the repository's work.

Hand editing also [duplicated already indexed targets](#shared-document-rewrite-lost-entries--manual-index-duplicate-insertion).
These are two failure modes of maintaining the same shared catalog: read the
live document, search the exact target and change its single entry. Keep
missing-target and duplicate-occurrence checks distinct. Both original
records below retain their evidence and design choices.

<a id="shared-document-rewrite-lost-entries--what-happened"></a>
## What happened

On 2026-10-10 this lessons lane regenerated `archive/lessons.md` from a scratch catalog. [275a028c](https://github.com/eunomia-bpf/ebpfos/commit/275a028c) removed the four historical entries just added by [7d987697](https://github.com/eunomia-bpf/ebpfos/commit/7d987697): callback closure, substituted addresses, verified/executed program divergence and concurrent JIT retirement. The subsequent working-tree audit found those files unindexed, along with the unread-timer lesson. Concurrent arena/BTF additions also appeared twice. [a357a0b2](https://github.com/eunomia-bpf/ebpfos/commit/a357a0b2) restored the missing entries and removed duplicate lines. The operator then required individual index edits and removal of the helper; the scratch index writer was deleted. No lesson source file was lost.

The October 11 [incremental replay publication control and CSV](../history/wk-runs/wk-replay-publication-20261011T0506.md) reproduce the same stale-document failure in WK's timing publisher. It captured the canonical page before a long replay, then dropped loss/image annotations published during that replay. Reading the current page at publication retains those annotations and the canonical counts; the captured page remains a fallback when absent. The replay's own raw count page stays separate. The before/after host control and 154 host tests establish reporting behavior only, with no new KVM verdict or latency measurement. The already running controller had imported the old publisher, so its final publication still needs reconciliation; later controller boundaries adopt the repair. Raw: `results/wk-replay-publication-20261011T0506/`.

<a id="shared-document-rewrite-lost-entries--root-cause"></a>
## Root cause

The scratch catalog lagged the live document. Replacing the file treated that private snapshot as authoritative and could both drop committed additions and duplicate insertions made concurrently. Rechecking Git status exposed changes but did not merge document contents.

<a id="shared-document-rewrite-lost-entries--options-and-trade-offs"></a>
## Options and trade-offs

A full rewrite conveniently imposes ordering, but hides unrelated removals and violates the requested hand-maintained documentation workflow. Serializing every documentation lane would avoid some races at the cost of useful concurrency. Individual line edits against the live index take more care and make each insertion reviewable; they preserve unrelated entries without a second source of truth. Read-only checks can find duplicate links and committed files missing from the index. This has documentation effort only: it changes neither Linux semantics, stock admission nor runtime performance, and preserves the evidence needed to assess [Design P2–P6](../../docs/design.md).

<a id="shared-document-rewrite-lost-entries--decision-and-rule-location"></a>
## Decision and rule location

The index is edited by individual line patches and the regeneration helper is removed. Shared-checkout ownership and explicit-path commits remain in [AGENTS.md](../../AGENTS.md); this lesson explains the observed failure rather than adding another workflow rule.

<a id="shared-document-rewrite-lost-entries--notice-it-early"></a>
## Notice it early

Read the live diff before staging: a small addition should not remove another lesson. Compare unique index links against lesson files committed at the chosen review boundary, and preserve later additions while checking that boundary.

<a id="shared-document-rewrite-lost-entries--related-lessons"></a>
## Related lessons

[Shared checkout commits](../../docs/lessons/shared-checkout-commits.md), [archive relocation](retained-archive-layout.md#archive-relocation), [stale output files](stale-output-files.md).


<a id="shared-document-rewrite-lost-entries--manual-index-duplicate-insertion"></a>
## manual-index-duplicate-insertion

<a id="shared-document-rewrite-lost-entries--manual-additions-duplicated-existing-lesson-links"></a>
### Manual additions duplicated existing lesson links

Editing an index by hand preserves neighboring entries, but does not prevent adding a second line for an already indexed file. Checking only the file's existence and the new patch misses that overlap; the exact link target must be checked before insertion.

<a id="shared-document-rewrite-lost-entries--what-happened-1"></a>
#### What happened

On 2026-10-10 this lessons continuation added links for scalar muxes in [239a437f](https://github.com/eunomia-bpf/ebpfos/commit/239a437f) and mixed snapshot headers in [c8d5c44a](https://github.com/eunomia-bpf/ebpfos/commit/c8d5c44a). Both files already had lines in [the source-boundary index](https://github.com/eunomia-bpf/ebpfos/blob/83659f1e/archive/lessons.md). The documentation validator rejected two duplicate targets. Literal edits removed the added duplicates and combined the useful summaries into the existing lines. No index regeneration or deletion of another lesson was used.

`results/lessons-effects-and-context-review-20261010/` retains the compressed inventory and documentation checks, cited by [the continuation analysis and CSV](../history/2026-10-10-lessons-effects-and-context-followup.md). This is a documentation error and correction, not compiler or guest execution.

On 2026-10-10 [1f97c558e](https://github.com/eunomia-bpf/ebpfos/commit/1f97c558e6)
added another extraction-range link even though
[439f16f41's source index](https://github.com/eunomia-bpf/ebpfos/blob/439f16f410a4bfacbbcccaa6517dda4b5a8d11cb/archive/lessons.md)
already contained that exact target. The continuation's uniqueness check
refused the duplicate. Literal removal preserves the producer's original
summary, and [the review analysis/CSV](../history/2026-10-10-lessons-extraction-and-state-followup.md)
cites `results/lessons-extraction-and-state-review-20261010/`, retaining the
failed check and actual blame evidence. No generator or foreign-line overwrite
is used. An index-only membership set can hide multiplicity; count exact
occurrences before treating a target as absent or uniquely indexed.

<a id="shared-document-rewrite-lost-entries--root-cause-1"></a>
#### Root cause

The continuation assumed that newly encountered lesson files were unindexed without searching their exact targets. The frozen index establishes that the lines already existed; concurrent work was not the cause of these two duplicates.

<a id="shared-document-rewrite-lost-entries--options-and-trade-offs-1"></a>
#### Options and trade-offs

Regenerating the index risks the separate observed loss of other lanes' entries and violates the operator's direction. Literal target search plus a single-line edit preserves neighboring work with small review effort. Appending first and relying on final checks caught this mistake but added a failed check and cleanup. These choices affect documentation effort and clarity; Linux semantics, stock verification and runtime performance are unchanged. Accurate distinct evidence records fit [Design Measurement](../../docs/design.md).

<a id="shared-document-rewrite-lost-entries--decision-and-rule-location-1"></a>
#### Decision and rule location

The index retains one line per target and remains manually edited. [AGENTS.md Git workflow](../../AGENTS.md) owns explicit paths and preservation of shared work; [the index](../../archive/lessons.md) records the operator's manual-edit direction. No product gate or duplicated architecture rule is added.

<a id="shared-document-rewrite-lost-entries--notice-it-early-1"></a>
#### Notice it early

Search the exact `lessons/<slug>.md` target before adding a line. If it exists, change that line; verify uniqueness against the actual index after the edit. A new file found during history review may already have been indexed.

<a id="shared-document-rewrite-lost-entries--related-lessons-1"></a>
#### Related lessons

[Index regeneration lost entries](shared-index-maintenance.md#shared-document-rewrite-lost-entries), [competing current claims](competing-current-claim-documents.md), [shared build races](shared-build-output-races.md).

The P lane update in `927ef425c` retained the old Oracle cell when forming its row prefix, then appended the replacement, giving five cells under a four-column header. The next readback caught it; removing only the old cell restores the four-column row and preserves the current handoff. Evidence is the committed before/after `docs/implementation.md` diff. Count cells against the actual header before publishing a shared table edit; a one-line Git diff alone does not catch a duplicated cell.

The [October19 published-cost intake](../../experiments/eval/usefulness-main/intake_costs.py) had the same loss risk within one CSV cell: rebuilding everything after its cost marker would discard the later Git ordinary-loop result. Inspection catches this before the refresh. Replacing only the recognized cost clause preserves that suffix while updating the committed U cohort to217/279 body comparisons. [Three repeated output readbacks](../../experiments/eval/usefulness-main/overhead-intake-readback.csv) are byte-identical at fixed source40c13eaa4 and explicitly retain the Git clause, with zero compiler/KVM calls. Idempotence alone would not catch a consistently erased suffix; the retained application clause is checked too.


<a id="index-check-crossed-publication-snapshot"></a>
<a id="index-check-crossed-publication-snapshot--a-final-index-check-crossed-the-reviews-publication-snapshot"></a>
# A final index check crossed the review's publication snapshot

A history review checked a fixed publication cohort, then its final link pass
followed newer entries from the shared working index. Three pending documents
referenced a report that did not yet exist. The failure concerned mixed review
membership, not the already checked source or a compiler result.

<a id="index-check-crossed-publication-snapshot--what-happened"></a>
## What happened

On 2026-10-10, the [pointer/cache review](../history/2026-10-10-lessons-pointer-and-cache-followup.md)
first checked 1,086 targets at publication `4de324a3`. During its final check,
three later assembly/type lessons linked `ALLOCATED-TAILS-20261010.md` before
that report existed in the working tree or fixed source. The check failed;
the concurrent index entries were kept. Raw
`results/lessons-pointer-and-cache-review-20261010/later-index-check-failure.json.gz`
retains the named targets, error and phase. The review's adjacent CSV and
compressed final checker retain the corrected membership and exclusions.
This was a host documentation diagnostic, with no compiler or guest call.

<a id="index-check-crossed-publication-snapshot--root-cause"></a>
## Root cause

The checker reread the live index while using a fixed source for historical
target resolution. It therefore included work outside its publication snapshot.
The missing report was real at that check; no conclusion about its later
completion or compiler validity follows from this failure.

<a id="index-check-crossed-publication-snapshot--options-and-trade-offs"></a>
## Options and trade-offs

Waiting for every newer lane to finish has open-ended effort and changes the
review's scope. Deleting pending entries would overwrite authorized concurrent
work. Checking the named committed membership plus this lane's new files keeps
the review reproducible, at the cost of explicitly excluding later link scope.
Live index uniqueness and summary formatting can still be checked globally.
This changes no Linux semantics, stock acceptance or performance result; it
supports honest evidence under [AGENTS.md](../../AGENTS.md) and [Design Measurement](../../docs/design.md).

<a id="index-check-crossed-publication-snapshot--decision-and-rule-location"></a>
## Decision and rule location

The retained review checker fixes publication membership and reports later
exclusions; the hand-written shared index keeps all concurrent lines. The
existing execution-evidence rule in AGENTS.md owns honest scope. No new
publication gate or product rule is added.

<a id="index-check-crossed-publication-snapshot--notice-it-early"></a>
## Notice it early

Keep the source, publication membership and live-index checks distinct. A
pending newer link must not silently enlarge a claimed completed review.

<a id="index-check-crossed-publication-snapshot--related-lessons"></a>
## Related lessons

[Shared-checkout commits](../../docs/lessons/shared-checkout-commits.md),
[lost index entries](shared-index-maintenance.md#shared-document-rewrite-lost-entries),
[unpublished reader records](reader-restart-unpublished-records.md).


<!-- End of merged records. -->
