# Rebinding a wake callback with an existing sleeper

**Native diagnostic; zero eBPF admission credit.** Four-vCPU SMP KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. A thread uses
`prepare_to_wait`, a readiness predicate, `schedule` and `finish_wait`.
Old/new callbacks count invocations and call `default_wake_function`.
Confirm the task descheduled in `TASK_UNINTERRUPTIBLE` before replacement.

| Sequence | Cases | Result | Readiness publication to task join |
|---|---:|---|---:|
| Detach under queue lock; publish/wake while absent; re-add new callback | 1 | True readiness, task asleep for 20.23 ms; neither callback ran; repair wake releases it | Not comparable |
| Detach as above; recheck readiness after re-addition and wake again | 8 | One new callback, no old; empty queue after `finish_wait` | 30.34–74.61 µs |
| Keep linked; rebind callback under queue lock; publish/wake once | 8 | Same successful result | 28.07–32.90 µs |

All 17 corrected cases match expectations; module unload reports no warnings.
Controller places gap wakeups deliberately, using a real sleeping task.
`list_del_init` preserves the detached node lifecycle for `finish_wait`.
Linked update under queue lock measures 50–200 ns. Timings include clock
overhead/scheduling; detach also includes re-addition/second wake. No latency
bound or ordinary-call cost follows. Cleanup clears callback/task pointer after join.

A retained condition does not wake an existing sleeper whose notification
entry is absent. Rechecking recovers this level condition; keeping the entry
linked avoids the gap and synchronizes callback selection with wake traversal.

**Setup failure retained:** `init_waitqueue_func_entry` left list links NULL;
later detachment faulted. `INIT_LIST_HEAD` before `prepare_to_wait` corrected
the setup. The crash is a failed setup, not a switch result.

**Open:** both native bodies stay mapped. Sleeping-frame replacement/restart,
exclusive waiter ordering, transient conditions, in-flight wake callbacks,
arbitrary removal ownership, layout migration, individual unloading and eBPF
admission remain untested. One-waiter-budget ordering is a follow-up question.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native wake-entry replacement control | 0 | Expected wake/state checked; eBPF comparison unrun |

[Passing console/build/identity logs, commands and analysis](../../../../../results/px1-wait-rebind-20261010b);
[failed setup logs and failure record](../../../../../results/px1-wait-rebind-20261010a).
Image read in place; temporary module/initramfs removed.
[Full record and command](../../../../../archive/history/2026-10-10-proto-wait-entry-rebind-rounds.md).
[Initialization lesson](../../../../../archive/lessons/px1-wait-entry-initialization.md).
[Preservation audit](../../../../../results/docs-cleanup-wait-entry-rebind-20261010.tar.gz).
