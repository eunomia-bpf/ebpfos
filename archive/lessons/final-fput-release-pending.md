# Putting the final file pin did not finish its release method

Dropping the last explicit file reference does not establish that all future
teardown methods have run. Ordinary user-task `fput` can defer final release
until return processing, even after an entered fault callback ends.
[Measured pending release](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/analysis.md).

## What happened

On 2026-10-10, [9d942b06](https://github.com/eunomia-bpf/ebpfos/commit/9d942b06df8a223461e0ae63165de6c8d7c44bed)
recorded all 56 third-sleep snapshots with the original owner at zero VMAs,
zero explicit pins and three completed fault callbacks, but its reader release
still pending. The copy thread put its final pin before sleeping in a
replacement fault. Original release ran 10.12–11.94 ms after the second
callback endpoint, including the next deliberate wait, and before the ioctl
returned. [Analysis and CSV](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/analysis.md)
cite compressed `results/px1-mapping-copy-third-fault-20261010a/`.

## Root cause

The [local fput implementation](../../kernel/fs/file_table.c) normally queues
user-task final release as task work. This source explanation matches the
snapshots; dispatch was not independently traced. Endpoint markers precede
validation/fput/return and do not prove code quiescence. Native writer/module
references kept inspection storage and code resident.

## Options and trade-offs

Counting only explicit pins is inexpensive but misses deferred release.
Retaining code until the actual release and its effects settle needs effect
bookkeeping and can delay retirement while preserving Linux teardown.
Forcing synchronous release or treating a marker as a join changes the
observed scheduling/lifetime contract. The compiled runtime must account for
deferred methods under [design Components](../../docs/design.md); this native fixture
demonstrates no component switch, stock admission or dispatch cost.

## Decision and rule location

[Design Components](../../docs/design.md) owns effect accounting and quiescence;
[implementation.md](../../docs/implementation.md) tracks its compiled implementation.
The pending owner snapshot is not a usable reference after final fput. This
diagnostic adds no product pin or verifier rule.

## Notice it early

Track pin release, callback return and final-release completion independently.
Inspect teardown-created effects before declaring an owner retired. Separate
source explanations from observed task-work traces.

## Related lessons

[Third fault and mapping owner](faulting-mapping-copies.md#px1-mapping-copy-third-fault),
[work created by final release](px1-deferred-release-work.md),
[callback identity](px1-work-callback-identity.md).

The [October19 RT candidate retirement](../../experiments/rt-live/memory-release-20261019-01-analysis.md) observes four root program IDs still available immediately after workload join,including in a guest without probes. Closing the producer FDs and reaping children did not establish completed kernel reference release. A bounded cold status read observes all four IDs become ENOENT on its fifth read in both final compiled guests;two fresh reloads then retire too. Source inspection suggests deferred task/file/observer teardown,but does not isolate the holder of each delayed reference. Keep immediate readbacks,explicit probe ownership and later ID removal separate;ID removal is not a direct physical JIT-page reclamation measurement. No forced synchronous kernel release,per-call work or verifier rule is introduced. Raw:`results/rt-memory-release-20261019-01/`.


The [October 20 compiled BPF inverse](../archive/experiments/rt-component-runtime/sha-init/layout-analysis.md)
recurs with a directly executable consequence. `sys_close` called from the
compiled runtime returned before final link release: 32 calls admitted on
another CPU before the manager returned still executed the replacement,
although the published binding selected the base. Native Linux run separately
had zero such calls. Explicit BPF_LINK_DETACH now removes a BPF-to-BPF extension
synchronously before admission opens; descriptor release remains deferred and
retains normal lifetimes. L1 records the exact attached link, so later release
of a detached descriptor cannot remove a newer registration of the same
resident program. The fixed pause-before-return differential observes zero
wrong versions; layout rollback also reattaches within that same invocation.
This changes link publication, not final file/program reclamation or verifier
semantics. Raw counterexample and fixed runs are named in that analysis.

The [revocable task views/CSV](../experiments/v-linking/task-revocation-20261024/analysis.md) deliberately drops controller view/program descriptors while an unprivileged child has revoked its binding and is still inside the old BPF graph. File release alone cannot free that graph: revocable views queue the same RCU-tasks and reliable stack audit as entry journals. Retained program IDs and a real EWOULDBLOCK module unload are observed inside the faulted invocation; after it returns, both IDs become ENOENT and the module unloads. Callback-address graphs refuse this mode until a separate owner can hold their lifetime. This restores future task bindings; it does not undo already-performed shared writes.

The [RT real global file update/CSV](../archive/experiments/rt-linking/global-file-update-20261024/analysis.md) repeats the boundary at a native entry journal: restore and journal close succeed, but immediate nonblocking module unload still returns EWOULDBLOCK. Keep the existing stack audit and retry ordinary unload within a bound; the measured global module unload needs32 attempts/131.57ms while an independent private file remains live. Do not treat journal closure as completed module release, or drop its source contract before its BTF lifetime ends. Bound diagnostic holder waits so an unexpected command result can drain and export its actual error instead of hanging cleanup. Retain the existing lifetime and stack checks.

The [October27 V console teardown/CSVs](../../experiments/v-linking/map-program-execution-20261027/analysis.md) retain an incomplete full-image native run whose inactive-console deallocation returns EBUSY immediately after all workload descriptors close, after three journal switches and before final restoration. Linux queues release_one_tty on a work queue; its con_cleanup drops the console port reference checked by vt_busy. That source path is consistent with delayed cleanup, but the exact remaining reference was not traced. The userspace measurement now retries only EBUSY, for at most 100 ten-millisecond sleeps, then requires successful deallocation and the original console-state/path assertions. [Actual retry counts](../../experiments/v-linking/map-program-execution-20261027/console-release.csv) record one successful ten-millisecond retry in the completed F1 run; the other four windows and the fresh native control need none. These remain separate from the failed immediate readback. No kernel/version body, lifetime rule or forced synchronous cleanup changes; this bounded observation is no proof of code reclamation.
