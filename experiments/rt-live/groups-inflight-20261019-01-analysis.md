# Parent view changes while two old-version services remain live

The common named task service now supports **spawn, job_status and join**.
Two concurrent credential services keep their different inherited compiled
versions while their parents select a third resident version, refuse an
incompatible offer, roll back, unlink and restore. The old workers remain
alive inside their request loops throughout those changes, then drain fully.
This extends runtime lifetime evidence; it does not remotely switch a running
child or pass full mutable shared-state acceptance. New in-place names: **0**.

Raw: `results/rt-groups-inflight-20261019-01/`. This is a scoped continuation of
[the paired/batch/adaptive case](groups-bulk-20261019-01-analysis.md), using
its byte-identical component objects and field tables. The chosen entry is
still `__x64_sys_getgroups`. It introduces no kernel change, native registration,
verifier semantic/budget change, source-policy change or whole-image batch.
The retained **ed435a749** execution image and matching SDK remain distinct
from the shared checkout's newer kernel gitlink. Actual guest version is
Linux7.1.8, Clang/LLD18.1.3, #6 SMP PREEMPT Oct12; the image and final controller/
manager/application hashes are extracted before each final launch.
[Identities](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/identities.csv).

## Shared interface and lifetime protocol

`tools/rt.py run` remains the sole guest runner. The workload plan generator
contains command data only. The previous synchronous exec implementation is
folded into the common workload owner used by task and global clients. Task
spawn starts one owned process tree and returns without draining it. Another
exec/spawn returns -EBUSY until join, protecting the existing waitpid(-1)
descendant drain from stealing another workload's children. Global background
operations explicitly refuse -EOPNOTSUPP. The task service drains outstanding
work at EOF before cleanup; successful exported histories require explicit join.

An optional ready pipe lets a cooperating application acknowledge its PID after
compatibility/warmup/rendezvous and just before its request loop. Missing or
malformed acknowledgements fail and cancel/drain the owned group. Cancellation
uses SIGKILL so an ignored SIGTERM cannot strand the leader before drain.
job_status uses waitid without reaping and records a cold CLOCK_MONOTONIC_RAW
check time. None of this adds work to ordinary component calls.
[Public command/protocol](../rt-component-runtime/README.md),
[fixture command](../../archive/experiments/rt-live/shared-groups/README.md).

The final plan preloads all three versions, then starts bulk inventory and
paired authorization workers. Each parent selects resident adaptive code,
attempts the previously unadmitted ngroups writer, rolls back, unlinks and
rolls back again. Every intervening status must still report the original
worker alive. The parent joins that tree, checks a second join refuses,
then executes/restores later versions and unwinds its full selection journal.
A duplicate spawn and an exec while the tree is active both refuse -EBUSY.
The incompatible offer refuses -ECANCELED without changing bindings/history;
its earlier actual verifier failure remains in the preceding source evidence.
[All final commands](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/live/named-commands.csv),
[refusals](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/refusals.csv),
[join/drain](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/drain.csv).

This is **generational selection**: the parent and future descendants use the
new view; existing children retain their inherited immutable view and code
lease. The existing L1 self-selection point is the native bpf syscall, outside
an old selected syscall frame. This test adds no remote process-group update
or arbitrary kernel-stack quiescence mechanism. Code rollback also does not
undo completed user copies. The interior `is_mergeable_anon_vma` policy was
considered but not routed through an unmodified native caller: current task
views directly bind syscall roots, and replacing that interior body still
requires its verified caller closure. No memory-policy replacement credit is
inferred from a syscall wrapper that continues to call the native policy.

## Actual KVM checks

The final observed pair and observer-free cost pair comprise **four workload
boots, 99,840 checked requests, 952 compatibility checks and 28 exact stdout
comparisons**, with matching per-job tables. Both workers inherit one real
4,097-GID group_info. Inventory sends its aligned count/serial record and
authorization its packed tag record through real pipes; all IDs, checksums,
allow/deny decisions and poisoned output buffers are validated. All17 count,
size, address and fault-prefix cases match native in each control/workload.
These are local service fixtures, not third-party production servers.
[Summary](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/application/summary.csv),
[checks](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/application/checks.csv).

The observed pair attributes **16,992 actual compiled calls** to the expected
worker versions. Another168 warmup-child calls are explicitly excluded rather
than awarded selected-root credit. All three resident versions execute in
control jobs; two different worker implementations run concurrently in the
long phase. Its two selected groups witness the same nonzero group_info.
The generic task reporter now understands spawn/join, snapshots the binding at
worker birth, checks recorded version identity when available, and preserves
older receipts whose binding format predates version metadata. The excluded
PIDs are exported separately. A counterfactual that relabels an old worker with
the parent's later version is rejected. Historical22-entry/354-call readback
still passes. [Generic report](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/live/readback.csv),
[versions](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/application/counts.csv),
[shared objects](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/application/objects.csv),
[excluded calls](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/live/task-counts-excluded.csv).

Across both final compiled guests, **24 status checks** report running=true and
fall strictly within their corresponding request-loop begin/end intervals.
Every explicit join reports successful leader exit and complete descendant
drain. The main background loops have positive overlap in all four native/
compiled arms. Several short32-request preflight/restoration controls do not
overlap; their actual intervals are retained, and no concurrency credit is
assigned to those controls. The reader's explicit `--concurrent-phase 12-inflight`
scope checks the long phase; its default all-phase check still refuses this
run. [Live-loop brackets](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/live-status.csv),
[all intervals](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/application/overlap.csv).

The compatibility obligations remain unchanged: native group/credential layout,
no good-version direct kernel-field writes, immutable group storage retained
by credential references, native user-copy contracts, synchronous helpers,
independent task leases, refusal before selection and fully restored journals.
These checks do not prove competing kernel-state writers, migration, queued
worker/IRQ routing, arbitrary mapping races or joint state/effect rollback.

## Whole-workload measurement and retained failures

Only the final observer-free pair supplies cost credit. Each long-phase client
processes16,384 complete wire requests; the observed pair uses8,192. Short
controls use32. Joint long-batch completion is **1.268186s compiled versus
1.533728s native**, ratio0.826865 (17.3% lower). Request distributions are:

| Client/arm | Median us | p95 us | p99 us | Maximum us |
|---|---:|---:|---:|---:|
| Inventory/native | 86.842 | 111.243 | 142.084 | 540.882 |
| Inventory/bulk | 44.151 | 66.521 | 91.662 | 483.429 |
| Authorization/native | 87.062 | 112.402 | 141.113 | 534.982 |
| Authorization/paired | 71.632 | 95.232 | 120.473 | 396.248 |

These include IPC, poisoning, validation, logging and client drain. They are
not isolated syscall/binding costs or an improvement caused by spawn/join.
The long phase has no equal-volume uniform adaptive control, so it cannot
supersede the preceding experiment's adaptive counterexample. Short-control
makespans have different volumes and must not be used as long-batch alternatives.
[Complete distributions](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/application/distributions.csv),
[all batch ratios](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/application/batch-contrasts.csv).

Five pairs/ten boots occurred in total. The first trial's worker finished before
cold adaptive verification completed (ten post-cold status checks false), and
its host validation also failed a malformed expectation-table layout. It gets
no live-switch or cost credit. The repaired resident trial passes, then the
final controller adds forced readiness cancellation and cold status-event
brackets. The two intermediate pairs have no final cost or causal-delta credit;
the controller was rebuilt in that scratch path before the final immutable
controller/application names and before-launch input extracts were retained.
An initial task-reader replay also exposed old bindings without a version field;
backward-compatible name checks retain that historical scope rather than invent
version identities. The all-phase overlap failure remains an expected negative
control, not a passed all-phase concurrency claim.
[Every attempt](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/attempts.csv).

Thirty-five host process/transaction controls plus two actual-table version
controls pass, including ignored-SIGTERM readiness failure, missing/wrong PID
acknowledgements, duplicate work rejection, failed-join drain, detached descendant
cleanup, unjoined receipt rejection and wrong-version rejection. Host controls
are diagnostics, separate from the final KVM evidence.
[Controls](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/controls.csv).

The step delivers a common asynchronous task-workload protocol and checked
birth-version attribution. It leaves the stronger usefulness-over-all-uniform-
choices criterion and full mutable PoCs5/6 open. Entry-refusal classes remain
the secondary task; no refusal-class or whole-image headline gain is claimed.

After evidence commit `d2b252e42` reached origin/main, inactive owned outputs
were retired largest first: **900 files / 14,761,652 bytes**
across20 paths. Compact final/intermediate counts,refusals and
distributions were pushed first. Final controller/application, prepared
component objects, matching image/SDK, source snapshot and command/build/input
receipts remain;both retained RT roots stay below3GiB. Raw workload output
paths above are now historical. [Inventory](../../archive/experiments/rt-live/groups-inflight-20261019-01-data/retirement.csv).
