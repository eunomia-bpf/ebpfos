# Sample count was treated as a computed confidence interval

Having several samples does not mean a confidence interval has been calculated. A report field that derives statistical evidence from repetition count overstates the analysis performed.

## What happened

The [June 15 performance review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-eval-osdi-performance-review-revision.md) found has_confidence_interval inferred from sample count. It separated repetition budget from an actual interval artifact and kept the interval field false until calculation existed. The [tail implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-eval-osdi-tail-latency-artifact.md) subsequently computed sample statistics and a mean interval using awk because local jq lacked sqrt. `results/eval-osdi/paper/20260615T-tail-artifact-pilot/` contained 70 rows across 35 groups, only two rows per group; its calculated intervals remained pilot-scale plumbing, not a release performance conclusion.

The July 28 [readdir preflight review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-preflight-result-review.md) retained a degenerate single-block interval rather than treating it as uncertainty over independent boots. A calculated interval such as [0.967, 0.967] from one block does not supply the planned ten-block inference. The formal matrix and stopping rule remained unchanged despite unfavorable preflight direction; a preflight was diagnostic, not a sample-selection opportunity.

## Root cause

The first predicate substituted input availability for completed statistical analysis. The review directly identifies that substitution; interval validity also depends on the stated sampling unit and method.

## Options and trade-offs

Computing and reporting the interval’s estimand, method and actual samples adds analysis effort but makes the uncertainty claim assessable. Keeping only sample count is cheaper and honest if no interval is claimed. A mean interval does not establish a percentile interval, independent guest repetitions or syscall tails; increasing batch size changes the measured quantity. These choices affect performance evidence, not Linux behavior or stock admission, and fit today’s bounded Measurement requirements.

## Decision and rule location

The historical fields distinguished repetition and actual interval calculation, with pilot scope retained. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own honest evidence; no generic statistical gate follows from this repair.

## Notice it early

Trace each statistical label to an executed calculation over the reported sampling unit. State what quantity the interval covers and retain its method beside the sample count.
