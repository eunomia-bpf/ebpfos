# Replacing a descriptor does not redirect the operation already using its file

[This native KVM prototype](../../experiments/proto/pipe-inflight-fd-rebind/README.md)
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

[Analysis and retained raw path](../../experiments/proto/pipe-inflight-fd-rebind/analysis.md)
and [24-row CSV](../../experiments/proto/pipe-inflight-fd-rebind/measurements.csv)
provide the evidence. Lane LS maintains the lesson index.
