# A final index check crossed the review's publication snapshot

A history review checked a fixed publication cohort, then its final link pass
followed newer entries from the shared working index. Three pending documents
referenced a report that did not yet exist. The failure concerned mixed review
membership, not the already checked source or a compiler result.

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

## Root cause

The checker reread the live index while using a fixed source for historical
target resolution. It therefore included work outside its publication snapshot.
The missing report was real at that check; no conclusion about its later
completion or compiler validity follows from this failure.

## Options and trade-offs

Waiting for every newer lane to finish has open-ended effort and changes the
review's scope. Deleting pending entries would overwrite authorized concurrent
work. Checking the named committed membership plus this lane's new files keeps
the review reproducible, at the cost of explicitly excluding later link scope.
Live index uniqueness and summary formatting can still be checked globally.
This changes no Linux semantics, stock acceptance or performance result; it
supports honest evidence under [AGENTS.md](../../AGENTS.md) and [Design Measurement](../design.md).

## Decision and rule location

The retained review checker fixes publication membership and reports later
exclusions; the hand-written shared index keeps all concurrent lines. The
existing execution-evidence rule in AGENTS.md owns honest scope. No new
publication gate or product rule is added.

## Notice it early

Keep the source, publication membership and live-index checks distinct. A
pending newer link must not silently enlarge a claimed completed review.

## Related lessons

[Shared-checkout commits](shared-checkout-commits.md),
[lost index entries](shared-document-rewrite-lost-entries.md),
[unpublished reader records](reader-restart-unpublished-records.md).
