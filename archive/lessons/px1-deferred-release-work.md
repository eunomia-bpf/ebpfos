# Final release can create work that outlives that release

A final file-release callback can create another asynchronous owner. Waiting
for that release cannot settle all of its descendants, and joining its work
does not clear callback addresses in surviving storage.

## What happened

On 2026-10-10, [efc6267c](https://github.com/eunomia-bpf/ebpfos/commit/efc6267c64eb823d73f82edcf1e246010a70eae0)
published these native results and the adjacent 66-record CSV.
The [native KVM prototype](../../experiments/proto/archive/runtime/deferred-release-work/README.md)
completed 64 final file releases while work created by those releases still
owned an object reference. Ordinary user-task `fput` deferred release until
return processing. Returning from the dropping ioctl completed release, but
its new work was either pending behind an ordered queue's blocker or already
sleeping. Waiting for final release therefore did not settle all of its
effects. See the [analysis](../../experiments/proto/archive/runtime/deferred-release-work/analysis.md)
and [CSV](../../experiments/proto/archive/runtime/deferred-release-work/measurements.csv), covering
`results/px1-deferred-release-work-20261010a/` (build failure) and
`results/px1-deferred-release-work-20261010b/` (execution).

Pending cancellation skipped 16 bodies and returned true. Running cancellation
joined 16 bodies and returned false; false did not mean that it failed to wait.
Flush ran the other 32 bodies. With deliberate holds, total fixture drains
took 3.096–3.176 or 20.105–20.208 ms. Pending cancellation's drain also joined
the queue blocker and reached 3.669 ms in one case; it is not an isolated API
cost. All 64 work references were released and objects freed on close.

## Root cause

The release method explicitly acquired a work-owned reference and queued
another callback. Finishing its own frame did not discharge that reference.
Cancellation and joining also did not erase the stored address.
[Observed transitions](../../experiments/proto/archive/runtime/deferred-release-work/analysis.md).

## Options and trade-offs

Waiting only for final release is cheap but misses its newly created effects.
Flushing preserves execution of queued work and waits through deliberate
holds; pending cancellation skips a body, changing behavior unless the source
shutdown contract permits it. Running cancellation still joins the body.
These routes require queue/work analysis and can block. Clearing or rebinding
a callback separately settles surviving storage, but cannot replace joining
an execution already using it. This fits [design component effects and
quiescence](../design.md); no generic cancellation rule, stock admission or
dispatch cost follows from the instrumented native drain timings.

## Decision and rule location

Every surviving `work_struct` still stored the original callback address
after draining. A join establishes no outstanding instance here; it does not
remove that pointer from storage. The compiled component runtime must account
for effects created during teardown, join executions that have already begun,
and remove or replace retired callback addresses in surviving objects. This
fixture kept native text resident and freed all storage before module removal;
it did not retire real component code or test concurrent re-enqueue.

[Design Components](../../docs/design.md) owns effect/quiescence obligations;
[implementation.md](../../docs/implementation.md) tracks the compiled runtime.
This fixture supplies bounded native evidence, not completed retirement.

The first build also exposed a kernel API fact: `no_llseek` is absent in this
kernel. Removing the unused file-operation initializer allowed compilation;
the failed build remains a separate diagnostic record, without a KVM claim.
See [the missing file-operation symbol](removed-no-llseek-fixture.md).

## Notice it early

Follow teardown-created descendants and references. Observe pending and
entered bodies separately, use the actual join API, and inspect surviving
callback fields after draining. Endpoint markers are not return/join
completion, and deliberate holds are not dispatch costs.

## Related lessons

[Deferred final fput](final-fput-release-pending.md),
[work left by timer shutdown](delayed-work-and-queue-retirement.md#px1-timer-shutdown-leaves-work),
[workqueue join scope](delayed-work-and-queue-retirement.md#px1-workqueue-join-scope),
[flush return versus completion](flush-return-versus-work-completion.md).
