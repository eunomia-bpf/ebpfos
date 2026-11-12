# Minimal configuration: the stopped live transaction, what it measured

## Question and scope

The live-replaceable number (docs/measurement.md, number 5) for the minimal
configuration, from the entry-link arm of `experiments/measure/live_transaction.py`.
This run was **stopped** at 08:50 UTC 2026-11-12 and is a partial result, not
the published number.

## Setup

Tree `/workspaces/store/trees/edit-loop-native`, 01-minimal, image linked at
01:24 UTC from the kernel pinned at `1de70b49f` **before** the conditional-tail
publication fix (kernel `74dc902d1`). Guests: 4 vCPUs, 4 GiB, three at a time
(the count now follows available memory). Raw: `TREE/raw/measure-live-20261112T013513Z`
and `TREE/raw/steps-01-minimal-live`.

## Result

`experiments/measure/live_summary.py` over the retained receipts
([live-partial.csv](live-partial.csv)):

| Field | runtime arm (entry link) |
|---|---:|
| Definitions in the image | 19,688 |
| Published and restored | 19,268 |
| Instruction-pointer samples | 917,088 |
| Tiers in the transaction | verified 6,904, trusted 12,784 |
| Functions witnessed executing while published | 1 |
| Batches with no completed result | 6 (halving leaves of batch-004, -006, -009) |
| Top cause among the unattempted | `missing_publication_record` / `missing_unique_source_copy_coverage`, 420 each |

The compiled-kernel arm (per-view rule) had not started: the entry-link arm was
still isolating a crash in `__rmqueue_pcplist` (a published **trusted** body,
`LIST_POISON2` neighbour, then a bad page map in `exit_mmap`), from an image
built before kernel `74dc902d1` fixed conditional tail branches during
publication. USECASE's isolated `__folio_put` replay on the fixed kernel
publishes, restores and matches Native
([analysis](../../../usecases/uc1-specialized/live-crash/analysis.md)).

## Limits

- Arm 1 of 2, and inside it 19,268 of 19,688 definitions; 420 stayed
  unattempted because their batch halves were still being isolated.
- The witnessing count (1) is a sample, not coverage: 917,088 samples land
  mostly in Native and idle code.
- The image predates the publication fix, so its failures include ones that
  fix removes. **The live-replaceable number is rerun on a rebuilt image.**

## Conclusion

19,268 definitions of the minimal configuration published through the entry
link and were restored, with workload output equal to Native in every completed
batch. No live-replaceable number is claimed from this run.