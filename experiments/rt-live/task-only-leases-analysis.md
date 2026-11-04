# Task-only leases across scheduler, mmap and time entry versions

Two process groups now execute the four previously published source exports
with **no producer program descriptor, view descriptor or compiled observer
remaining**. Restoring the first group retires its four program graphs while
the peer's four remain live; restoring the peer retires those four before
either group exits. Separate native and compiled four-vCPU/2GiB KVM boots pass
**64 graph-lifetime observations** across four stages. The native control
publishes the same eight graphs but selects native: all eight disappear as
soon as view descriptors close. Only `ENOENT` counts as retirement.
[Lifetime rows](../../archive/experiments/rt-live/task-only-leases-data/leases.csv),
[arms](../../archive/experiments/rt-live/task-only-leases-data/arms.csv).

The three primary boots—original Linux, native selection on the retained task
image, and compiled selection on that image—pass **3,096 functional rows**,
24 exact native-equal BusyBox blocks and eight shared backing-object cells
per guest. Each group retains its selected version while its children fork,
exercise the actual syscall entries and exec; a separate BusyBox child
inherits the selected view. Each BusyBox block performs eight file
copy/compare/read/remove iterations. All descendants complete before the
parent's graph readback and restore. Invalid descriptor/type selections still
refuse without losing the current binding. The two groups share a real
`MAP_SHARED` object, while original mmap locking and other native stateful
callees remain under the checked declared boundary.
[Functional results](../../archive/experiments/rt-live/task-only-leases-data/functional.csv),
[BusyBox](../../archive/experiments/rt-live/task-only-leases-data/busybox.csv),
[selection/restore](../../archive/experiments/rt-live/task-only-leases-data/selection.csv).

The previous test retained parent view descriptors and compiled observers
until groups finished; its collective graph release did not isolate a task
lease. This extension makes that ownership distinction executable. A parent
barrier first waits for both groups to select and close their inherited view
descriptors, then closes its own descriptors. Graph-ID lookups close their
own temporary descriptor immediately. No compiled observer is attached in
these primary arms. Groups wait at barriers after all work; the parent lets
one group restore through the native BPF syscall, checks independent graph
retirement while both group tasks are still held, then releases the peer.
The manager program and diagnostic BTF objects own none of the eight target
graphs. Final ID checks report eight releases in each non-oracle guest.
[Admissions](../../archive/experiments/rt-live/task-only-leases-data/admission.csv),
[final releases](../../archive/experiments/rt-live/task-only-leases-data/released.csv).

A fourth, separately observed compiled regression preserves the earlier
native/O0/O2/swap/restore phases and matches **810/810 expected actual entry
calls across36 PID/version/function cells**. Its1,032 functional rows and eight
BusyBox blocks also pass. This observer-bearing arm is explicitly separate
from the task-only evidence: there is no exact compiled-call-count claim for
the observer-free primary. Across all four boots:4,128 functional rows,
32 BusyBox blocks,24 final graph releases,zero controller errors.
[Regression routing](../../archive/experiments/rt-live/task-only-leases-data/regression-routing.csv),
[raw counters](../../archive/experiments/rt-live/task-only-leases-data/regression-observed.csv).

The four roots are `__x64_sys_sched_get_priority_max`,
`__x64_sys_sched_get_priority_min`, `__x64_sys_mmap` and `__x64_sys_time`.
Both source O0/O2 versions, all authorities and final IR remain exactly the
previous canonical inputs:16 retained artifact references. This step changes
only the cold experiment controller. No kernel, compiler, BPF/JIT component
code or call-path instruction changes; existing task-table load/indirect call
stays. No new timing samples; per-call medians/tails remain unknown.
[Canonical readback](../../archive/experiments/rt-live/task-only-leases-data/canonical-inputs.csv),
[exact image identities](../../archive/experiments/rt-live/task-only-leases-data/images.csv).

This is bounded same-source specialization and ownership/restore evidence,
not acceptance of PoC5 or6. No deterministic selected sleeping-frame witness,
queued descendant effect rollback, two layout versions, source-derived
inverse contracts, two different stateful scheduler algorithms, or checked
worker/IRQ propagation is established. Explicit representation,
synchronization/lock-order, ownership/lifetime, callback, in-flight, migration
and rollback obligations retain those gaps.
[Compatibility obligations](../../archive/experiments/rt-live/task-only-leases-data/compatibility-obligations.csv),
[scope](../../archive/experiments/rt-live/task-only-leases-data/scope.csv).

Unique linked function count is unchanged by these four already published
roots. The common2,422-entry runtime358 cohort and these task-context boots
retain separate image identities. A bounded new arrival cut is handled
independently; no whole-image compilation/admission batch or new performance
study runs here. Existing x64 syscall-root/CFI-disabled scope remains.

Raw execution: `results/rt-task-only-leases-20261017-01/kvm/`.
Exact runnable inputs, frozen controller dependencies, build/KVM recipes and
all four guest transcripts/outputs are retained in CRC-read `inputs.zip` and
`outputs.zip` under that run. The actual images and canonical source inputs
remain in `results/rt-task-syscall-context-20261017-01/`; original Linux boots
the retained earlier task image. [Replay archives](../../archive/experiments/rt-live/task-only-leases-data/archives.csv).
Prior pushed cleanupaa11b0ce8 removed47,880 files/1,116,962,816 allocated bytes;
current duplicates retire after this report and extracts are pushed.

After c4e27fc4b was pushed, retired only this step's duplicate build and raw
KVM trees: **344 files/15,806,464 allocated bytes**. All16 canonical
references,four retained image files and two replay ZIPs remain SHA256-identical;
ZIP CRC readbacks pass. Two RT build roots remain. Counts sum unique owned
file blocks,not net filesystem reclamation.
[Retirement](../../archive/experiments/rt-live/task-only-leases-data/retirement.csv),
[readbacks](../../archive/experiments/rt-live/task-only-leases-data/retirement-checks.csv).
