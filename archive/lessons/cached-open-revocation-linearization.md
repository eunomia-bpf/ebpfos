# A cached FUSE open could finish after withdrawal acknowledgement

Checking a dynamic permission only in lookup misses opens through a cached inode. Checking it again in open still leaves a race if the update can acknowledge before an already-authorized open registers its backing file and replies.

## What happened

The August 7 [Spindle RQ2 preflight attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/16722b11/docs/tmp/2026-08-07-spindle-rq2-preflight-attempt-2.md) records a withdrawn loader exiting zero and backing opens increasing 20 to 23 through long-lived FUSE caches. The first open-time state check was rejected in review because it could read old state and complete after acknowledgement. Repair held the inode mutex from state check through passthrough registration, counter update and successful reply; withdrawal published its state under that mutex, then unlocked and invalidated before sending its acknowledgement. Raw: results/experiments/spindle-staging-rq2-preflight/20260808T060509Z-w6-rq2-preflight04/. This record admitted a fresh run; direct pathname absence still needed the later [invalidation repair](fuse-invalidation-visible-state.md).

The [actual callback/control source](https://github.com/eunomia-bpf/ebpfos/blob/16722b11/experiments/spindle_staging/namei_ext_spindle_staging_rq2.c) makes that boundary precise: `rq2_fuse_open()` holds the inode mutex through `fuse_reply_open()`, while `rq2_fuse_publish_withdrawal()` takes a stable inode reference, acquires the mutex, stores the withdrawn bit, unlocks and drops the reference. The control loop then invalidates and writes its response. The acknowledgement itself is not sent under the inode mutex. Also, reopening the lower FD happens before the mutex/state check; a rejected open closes that FD. The repair therefore orders passthrough publication and reply submission, not every lower-file open effect or revocation of previously returned descriptors. Source inference: ordering those sends alone does not observe the application's exact syscall-return boundary. No paused in-flight open/update guest control is recorded in the cited repair.

The [formal04 review](https://github.com/eunomia-bpf/ebpfos/blob/9838f35a/docs/tmp/2026-08-07-spindle-rq2-formal04-result-review.md) records bounded fresh post-withdrawal absence and unchanged FUSE backing-open counters in ten FUSE boots at `results/experiments/spindle-staging-rq2/20260808T084214Z-w6-rq2-formal04/`. That result closes those observed postconditions with the separate connection-epoch repair; it does not fill the forced in-flight syscall-completion gap. Neither kernel stock admission nor all-context replacement follows from these native FUSE observations.

## Root cause

Cached lookup avoided the initial policy decision. The proposed unsynchronized second check did not establish an ordering between authorization, completion and update acknowledgement.

## Options and trade-offs

Serialize the complete authorization/commit interval with acknowledgement using the existing lock, at synchronization and contention cost. The cited callback already took this mutex; extending its held interval changes potential contention rather than adding a new steady-state lock acquisition. No isolated extension cost was measured. Holding only an atomic state load leaves the completion race; invalidating caches alone may not revoke operations already in flight. An epoch protocol can permit old operations if its acknowledged semantics explicitly say so, at greater lifetime/protocol effort. These choices preserve the stated OS effect boundary and require separate source/stock safety obligations; host review establishes no throughput or universal replacement proof.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own actual matched scope. The historical FUSE baseline synchronized its open completion with withdrawal. Current [design Execution and switching](../../docs/design.md) owns admitted in-flight work and effect retirement.

## Notice it early

Pause an open after its state check and attempt withdrawal. Identify when the backing registration, reply submission and actual syscall return occur relative to the acknowledged new state. The cited source separates those boundaries; a response-send order is not an observation of every receiver’s completion.
