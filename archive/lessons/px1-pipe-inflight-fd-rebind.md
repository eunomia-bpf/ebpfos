# Replacing a descriptor does not redirect the operation already using its file

Replacing a descriptor-table slot is not cancellation or a lifetime join for a call that already selected its file. Treating the new association as authority to redirect or retire the old operation can change Linux behavior while that operation still sleeps.

## What happened

On 2026-10-10 [fea1381a](https://github.com/eunomia-bpf/ebpfos/commit/fea1381a) published this native control with GCC/G++ 13.3.0, QEMU 8.2.2 and four-vCPU/512-MB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63. This lesson reviews its retained evidence, with no new guest execution or compiled eBPF admission.

[This native KVM prototype](../../experiments/proto/archive/process-versions/pipe-inflight-fd-rebind/README.md)
used reader/controller threads sharing one fd table. With a read asleep on a
ring or linear object, the controller replaced its numeric fd using dup2 from
the opposite object's reader, without a signal. All 24 cases passed. Every first
read consumed old-object bytes; all 12 replacement cases selected the new object
on their next read. Controls retained the original binding.

The old reader file remained alive while the call slept despite losing its
descriptor-table reference. Its final reader-file release ran after first return
in all replacement cases. New-object bytes remained queued during that old
call; no interrupted waits occurred. Final cleanup freed all 48 objects and
released all 48 reader files. Threaded dup2 took 0.750–1.610 us in this run.

All 24 first payloads, 24 second payloads and 12 control drains match 1,920 bytes. Both policies retain zero interrupted waits. Module unload records 84 successful read entries and 60 writes, with zero live objects or wrong-layout accesses. Reader-file presence counts final release observations, not kernel reference totals; repeated `run_*` CSV counters are not summed across cases.

## Root cause

An entered Linux read retains the file selected at lookup. Replacing the table
slot affects later lookups, while the old call's reference keeps its file,
operations and wait queue alive. This differs from signal restart, where the
old attempt unwinds and a new syscall lookup can select the replacement.
Publishing a new descriptor association is neither cancellation nor quiescence
for a blocked old call. Preserve the source's entry/lifetime boundaries.

A post-return ioctl through the same numeric fd also reports the new binding,
not the object used by the completed read. This experiment distinguishes them
using tagged bytes, per-object entry counts and a gate before the next call.
Reader-file presence counts are release observations, not private kernel file
reference counts or a general code-retirement proof.

The device and creation selectors are native diagnostics; no compiled eBPF,
actual code replacement, BTF migration or full pipe/exit contract was tested.
A TSC diagnostic split one row; extraction joins its recorded fragments while
preserving unchanged compressed raw and all timing outliers.

[Analysis and retained raw path](../../experiments/proto/archive/process-versions/pipe-inflight-fd-rebind/analysis.md)
and [24-row CSV](../../experiments/proto/archive/process-versions/pipe-inflight-fd-rebind/measurements.csv)
provide the evidence, with raw `results/px1-pipe-inflight-fd-rebind-20261010a/`. The old writer retains allocation lifetime after reader-file release, and no old pointer is used after its close. Measured intervals include clock/syscall/scheduling effects, not a component-switch latency bound.

## Options and trade-offs

Rebinding the fd for later entries preserves the source contract at normal lookup/reference cost. Redirecting a sleeping call to the replacement's layout or wait queue requires a faithful restart/migration boundary; changing the fd supplies none. Keeping the old file and code until that attempt returns is safe for this bounded control, but indefinite waits may delay retirement. Cancellation, migration and version retirement need additional compiler/runtime proof and effort and were not tested. [Design P4/P5/P10](../../docs/design.md) requires faithful calls and lifetimes; stock admission and compiled switching remain unmeasured. No near-native performance conclusion follows.

## Decision and rule location

[Design Safety and Per-process kernels](../../docs/design.md) own source entry, object lifetime and restart boundaries. The prototype records native file release separately from allocation release; Linux's entered read retains its selected file. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded evidence. No product gate or coexistence route is added.

## Notice it early

Hold a call asleep without a signal, replace its fd from a sharing thread, and tag old/new data. Gate the next call so its new lookup cannot obscure the first call's release. Record reader-file release separately from allocation and code retirement.

## Related lessons

[Signal-time fd replacement](px1-pipe-restart-fd-rebind.md), [interrupted pipe restart](px1-pipe-signal-restart.md), [sleeping inherited views](px1-sleeping-pipe-views.md), [work join scope](delayed-work-and-queue-retirement.md#px1-workqueue-join-scope).
