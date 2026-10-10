# Redirect treated a positive VFS hash return as failure

A filesystem callback’s nonzero return is not necessarily an error. Replacing its actual return convention with a generic Boolean test changes Linux lookup behavior.

## What happened

The [July 27 RCU-decision report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-rcu-decision-implementation.md) records a final-review blocker: redirect treated every nonzero d_hash result as an error, while the VFS callers treated only negative returns as errors. Both component and final-open redirect paths changed to the VFS `< 0` convention. The final KVM suite at `results/phase1/20260727T-rcu-decision-final/` passed 49 functional and 76 semantic cases. The report does not name an executed positive-return failure fixture; the defect was found in review.

## Root cause

The extension substituted its own Boolean error predicate for the source callback contract, as directly identified in the report.

## Options and trade-offs

Following the original sign convention is a small faithful repair. Treating all nonzero returns as failure is superficially conservative but rejects behavior accepted by Linux. Inventing a wrapper contract adds translation effort and must preserve every result. Stock verifier memory safety does not establish this semantic convention, and the corrected KVM cases do not prove every filesystem or any speedup. Current lifting must retain source control-flow predicates.

## Decision and rule location

[AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) owns actual safety and honest scope; [design Safety and Execution](../design.md) owns compiled context, lifetime and replacement. The namei implementation was retired; this record supplies no present stock compiler completion.

## Notice it early

Compare each rewritten callback test with its actual Linux callers. Distinguish Boolean, negative-error and value-bearing return contracts before changing control flow.
