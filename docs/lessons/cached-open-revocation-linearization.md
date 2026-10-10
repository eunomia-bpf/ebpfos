# A cached FUSE open could finish after withdrawal acknowledgement

Checking a dynamic permission only in lookup misses opens through a cached inode. Checking it again in open still leaves a race if the update can acknowledge before an already-authorized open registers its backing file and replies.

## What happened

The August 7 [Spindle RQ2 preflight attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/16722b11/docs/tmp/2026-08-07-spindle-rq2-preflight-attempt-2.md) records a withdrawn loader exiting zero and backing opens increasing 20 to 23 through long-lived FUSE caches. The first open-time state check was rejected in review because it could read old state and complete after acknowledgement. Repair held the inode mutex from state check through passthrough registration, counter update and successful reply; withdrawal published its state and acknowledged under the same mutex. Raw: results/experiments/spindle-staging-rq2-preflight/20260808T060509Z-w6-rq2-preflight04/. This record admitted a fresh run; direct pathname absence still needed the later [invalidation repair](fuse-invalidation-visible-state.md).

## Root cause

Cached lookup avoided the initial policy decision. The proposed unsynchronized second check did not establish an ordering between authorization, completion and update acknowledgement.

## Options and trade-offs

Serialize the complete authorization/commit interval with acknowledgement using the existing lock, at synchronization and contention cost. Holding only an atomic state load leaves the completion race; invalidating caches alone may not revoke operations already in flight. An epoch protocol can permit old operations if its acknowledged semantics explicitly say so, at greater lifetime/protocol effort. These choices preserve the stated OS effect boundary and require separate source/stock safety obligations; host review establishes no throughput or universal replacement proof.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual matched scope. The historical FUSE baseline synchronized its open completion with withdrawal. Current [design Execution and switching](../design.md) owns admitted in-flight work and effect retirement.

## Notice it early

Pause an open after its state check and attempt withdrawal. Identify when the backing registration and reply occur relative to the acknowledged new state.
