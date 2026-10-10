# Final release can create work that outlives that release

The [native KVM prototype](../../experiments/proto/deferred-release-work/README.md)
completed 64 final file releases while work created by those releases still
owned an object reference. Ordinary user-task `fput` deferred release until
return processing. Returning from the dropping ioctl completed release, but
its new work was either pending behind an ordered queue's blocker or already
sleeping. Waiting for final release therefore did not settle all of its
effects. See the [analysis](../../experiments/proto/deferred-release-work/analysis.md)
and [CSV](../../experiments/proto/deferred-release-work/measurements.csv), covering
`results/px1-deferred-release-work-20261010a/` (build failure) and
`results/px1-deferred-release-work-20261010b/` (execution).

Pending cancellation skipped 16 bodies and returned true. Running cancellation
joined 16 bodies and returned false; false did not mean that it failed to wait.
Flush ran the other 32 bodies. With deliberate holds, total fixture drains
took 3.096–3.176 or 20.105–20.208 ms. Pending cancellation's drain also joined
the queue blocker and reached 3.669 ms in one case; it is not an isolated API
cost. All 64 work references were released and objects freed on close.

Every surviving `work_struct` still stored the original callback address
after draining. A join establishes no outstanding instance here; it does not
remove that pointer from storage. The compiled component runtime must account
for effects created during teardown, join executions that have already begun,
and remove or replace retired callback addresses in surviving objects. This
fixture kept native text resident and freed all storage before module removal;
it did not retire real component code or test concurrent re-enqueue.

The first build also exposed a kernel API fact: `no_llseek` is absent in this
kernel. Removing the unused file-operation initializer allowed compilation;
the failed build remains a separate diagnostic record, without a KVM claim.
