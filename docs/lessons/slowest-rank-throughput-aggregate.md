# The reported Mean was not the mean of rank rates

A benchmark’s Mean column can summarize its own aggregate statistic rather than average individual worker rates. Misidentifying that statistic changes the claimed throughput and uncertainty interpretation.

## What happened

The [July 30 mdtest plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-plan-review.md) corrected the initial arithmetic-mean-of-ranks description. Pinned mdtest 4.0.0 takes the slowest post-barrier rank rate, multiplies by rank count, then summarizes that aggregate over iterations. With -i 1 its Max, Min and Mean describe the same one aggregate. The [plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-rq2-mdtest-cold-metadata-experiment-plan.md) froze the exact SUMMARY rate operation row and third numeric column, with equality at printed precision and zero standard deviation for one iteration. Host feasibility parsed six summaries; no guest mdtest result is implied.

## Root cause

The plan interpreted a familiar column label without tracing the producer’s aggregation and iteration boundaries.

## Options and trade-offs

Preserve the official statistic and sampling unit, at source/parser effort. Reporting individual rank rates can aid diagnosis but cannot silently substitute for the published aggregate. Recomputing rate from controller wall time adds setup work to a different estimand. Stock admission and Linux correctness stay separate; today’s performance comparisons must name the actual same-source quantity. No causal speed claim follows from parser conformance.

## Decision and rule location

The historical metric and parser were corrected. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own actual observations and bounded inference.

## Notice it early

Trace a summary column to the source calculation and vary one slow worker. Record rank count, iteration count and aggregation before computing paired ratios.
