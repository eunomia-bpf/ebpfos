# Census 934, first three batches: +101 verified, and where the rest went

Census 934 (`raw/verified-census-20261117T200619Z`, 17 batches, image
20:06:50Z / kernel `6f62d6e8f`) against census 917 (`…T122029Z`, identical
batches). Both at the frozen settings, 6,144 MiB per guest.

| Batch | verified 917 | verified 934 | Δ | rejected 917→934 | budget 917→934 | incomplete 917→934 |
|---|---:|---:|---:|---|---|---|
| 000 | 1,325 | **1,357** | +32 | 579 → 534 | 59 → 38 | 53 → 87 |
| 001 | 1,271 | **1,306** | +35 | 616 → 560 | 56 → 45 | 68 → 100 |
| 002 | 1,284 | **1,318** | +34 | 641 → 565 | 55 → 34 | 40 → 103 |
| **3 batches** | 3,880 | **3,981** | **+101** | 1,836 → 1,659 | 170 → 117 | 161 → 290 |

+101 is +2.6 points on this slice. The 177 fewer rejections and 53 fewer
budget stops are the two tree fixes doing their job; the +129 incompletes
are the same loads dying further along.

## The cost: signal 9 doubles

| | 917 | 934 |
|---|---:|---:|
| `load worker ended during this load (signal 9)` | 128 | **269** |

Rows in the same three batches, same settings. A load that two refusals used
to stop early now runs long enough to exhaust the worker's memory. `signal 9`
here is the guest's OOM killer, not a verifier verdict: the row carries no
diagnostic, no `cpu_ms`, no wall time.

This is the standing finding from `worker-loss-20261117.md`: the census's
6,144 MiB guest is the binding constraint once the verifier stops refusing
early. 269/6,047 in three batches projects to ~1,400 rows of 31,693 in a full
census, i.e. ~4.4 points of the whole image currently lost to guest RAM
rather than to a verifier rule.

Order of work that follows: finish this census (it measures the two tree
fixes at the frozen settings, which is what the rung needs), then raise the
census guest's memory and re-measure the signal-9 cohort, since a bigger
guest changes no verifier rule and costs no design decision.
