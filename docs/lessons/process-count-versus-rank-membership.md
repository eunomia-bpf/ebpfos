# A process-count threshold did not identify every MPI rank

Counting descendants in a workload cgroup cannot establish that the actual requested worker ranks entered that cgroup. Helpers can satisfy the count before some ranks are observed.

## What happened

The July 30 [mdtest implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-implementation-review.md) found the descendant threshold could pass before all MPI ranks appeared. The repair read OMPI_COMM_WORLD_RANK from processes actually found in cgroup.procs, required the exact 0..ranks-1 set plus timeout leader, and preserved PID/rank/command rows. Host feasibility passed; initial guest attempts stopped before mdtest. This is a review hazard, not an observed mis-scoped timed rank in a formal result.

## Root cause

The oracle counted processes without establishing their role in the requested workload.

## Options and trade-offs

Observe actual rank identities and placement at modest polling/recording effort. A threshold is cheaper but only measures population. Requiring arbitrary process names is fragile and can miss role identity; extending the observation window must not count a rank that never ran in the intended scope. Today’s native/compiled comparison needs the same actual workers and execution context. Stock admission and performance are separate; the repair itself supplies no rate result.

## Decision and rule location

The historical runner replaced population with actual rank-set evidence. [Design Execution and Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own context and bounded observations.

## Notice it early

Add helper descendants while delaying one worker. Verify the placement predicate still fails until every requested rank is actually observed.
