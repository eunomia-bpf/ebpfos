# Manual additions duplicated existing lesson links

Editing an index by hand preserves neighboring entries, but does not prevent adding a second line for an already indexed file. Checking only the file's existence and the new patch misses that overlap; the exact link target must be checked before insertion.

## What happened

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

## Root cause

The continuation assumed that newly encountered lesson files were unindexed without searching their exact targets. The frozen index establishes that the lines already existed; concurrent work was not the cause of these two duplicates.

## Options and trade-offs

Regenerating the index risks the separate observed loss of other lanes' entries and violates the operator's direction. Literal target search plus a single-line edit preserves neighboring work with small review effort. Appending first and relying on final checks caught this mistake but added a failed check and cleanup. These choices affect documentation effort and clarity; Linux semantics, stock verification and runtime performance are unchanged. Accurate distinct evidence records fit [Design Measurement](../design.md).

## Decision and rule location

The index retains one line per target and remains manually edited. [AGENTS.md Git workflow](../../AGENTS.md) owns explicit paths and preservation of shared work; [the index](../lessons.md) records the operator's manual-edit direction. No product gate or duplicated architecture rule is added.

## Notice it early

Search the exact `lessons/<slug>.md` target before adding a line. If it exists, change that line; verify uniqueness against the actual index after the edit. A new file found during history review may already have been indexed.

## Related lessons

[Index regeneration lost entries](shared-document-rewrite-lost-entries.md), [competing current claims](competing-current-claim-documents.md), [shared build races](shared-build-output-races.md).
