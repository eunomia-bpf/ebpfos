# Replacement and exclusive wait order

**Native diagnostic; zero eBPF admission credit.** Four-vCPU SMP KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2.
Three threads enroll sequentially using `prepare_to_wait_exclusive`, waiting
in `TASK_UNINTERRUPTIBLE` for resources consumed with `atomic_dec_if_positive`.
Confirm each leaves its CPU before enrolling the next: initial order 0,1,2.
Old/new callbacks count invocations and use `default_wake_function`.

Both replacement policies hold the queue lock, preserve exclusivity and allow
no wakeup during replacement. Tail insertion uses the same list operation as
`add_wait_queue_exclusive`. Publish one resource, wake with a one-exclusive-waiter
budget, and check the recipient completes while others remain descheduled with
zero callbacks/resumes/consumption. Supply two resources, `wake_up_all`, join
all threads and clear callback/task pointers.

| Sequence | Queue order before wake | First recipient, all eight cases | Publication to task completion |
|---|---|---|---:|
| Unchanged | 0,1,2 | Task 0, old callback | 29.43–138.14 µs |
| Rebind task 0, remove and append | 1,2,0 | Task 1, old callback | 29.83–106.42 µs |
| Rebind task 0 while linked | 0,1,2 | Task 0, new callback | 30.38–56.54 µs |

All 24 cases pass. Each first wake runs exactly one callback and consumes one
resource. Every task eventually resumes once/consumes one resource; every
queue is empty after cleanup. Module unload reports no warnings.
Locked replacement: removal/append 50–290 ns; linked update 50–70 ns,
including clock overhead. Completion includes scheduling/consumption, excludes
task joining. Samples establish neither latency bounds nor ordinary-call cost.

Membership, exclusivity and synchronization do not preserve queue position.
Traversal stops after the first successful exclusive wake for a budget of one;
appending postpones the moved task's access even without a notification gap.
Linked replacement preserves local order here; global FIFO scheduling/resource
acquisition is not established.

**Open:** both native bodies stay mapped. Sleeping-frame restart, concurrent
wakers, priority waiters, callback failure, entry storage migration, starvation,
code unloading and eBPF admission remain untested. Rebuilding exclusive entries
with default flags is a follow-up question.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native queue-position preservation control | 0 | Expected recipients/resources checked; eBPF comparison unrun |

[Raw console/build/identity logs, commands and analysis](../../../../../results/px1-exclusive-wait-order-20261010a).
Image read in place; temporary module/initramfs removed; no whole-image batch.
[Full record and command](../../../../../archive/history/2026-10-10-proto-exclusive-wait-order-rounds.md).
[Queue-order lesson](../../../../../archive/lessons/px1-exclusive-wait-order.md).
[Preservation audit](../../../../../results/docs-cleanup-exclusive-wait-order-20261010.tar.gz).
