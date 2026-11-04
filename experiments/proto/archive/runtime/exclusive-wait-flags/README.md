# Rebuilt wait entries and the exclusive wake budget

**Native diagnostic; zero eBPF admission credit.** Four-vCPU SMP KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2.
Three threads enroll sequentially with `prepare_to_wait_exclusive`, sleeping
in `TASK_UNINTERRUPTIBLE` on shared readiness; confirm each deschedules before
the next enrolls. Callbacks count old/new invocations and successful
`default_wake_function` returns.

Eight cases each: unchanged, default-flags replacement, flags-preserving
replacement. Initialize callback and list links, retain task pointer, swap
task 0's entry using `list_replace_init` under queue lock, publish replacement
address for sleeper's `finish_wait`, clear detached callback/task fields.
Only flags policy differs. Queue order stays 0,1,2; both bodies remain mapped;
no wake occurs during replacement.

Publish readiness and request one exclusive wake with `wake_up`. Count wakes,
completed tasks/resumes, confirm others remain descheduled; `wake_up_all`, join
and clear registrations. Readiness stays true; no contested resource/frame restart.

| Policy | Task 0 flags | First tasks released | Publication to first completions |
|---|---|---|---:|
| Unchanged | Exclusive | 0 | 29.58–103.26 µs |
| Default replacement flags | Non-exclusive | 0 and 1 | 43.81–136.12 µs |
| Retain flags | Exclusive | 0 | 24.79–211.09 µs |

All 24 cases pass; unload reports no warnings. `wake_up` returns **1 in every
case**, but default replacement wakes/completes **two tasks**: task 0 via new
callback, task 1 via old; task 2 waits for cleanup. Other policies initially
wake only task 0. All 72 tasks eventually resume once; queues end empty.
Locked replacement: default flags 50–240 ns; preserved flags 50–270 ns,
including clock overhead, excluding initialization. Completion includes scheduling
and both initial tasks in extra-wake cases; these are not comparable single-task
latencies, bounds or ordinary-call costs.

Callback, identity and position do not fully describe registration state.
Initializer clears `WQ_FLAG_EXCLUSIVE`; a rebuilt non-exclusive successful wake
does not spend the exclusive budget, so traversal also wakes the next exclusive
task. Return value counts exclusive wakes, not every released task.

**Open:** this deliberately omitted-field control establishes neither resource
corruption nor arbitrary flag-copy safety, in-flight callback handling, frame
migration, code unloading, general wait-queue correctness or eBPF admission.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native wait-registration flags control | 0 | Expected wakes/resumes checked; eBPF comparison unrun |

[Raw console/build/identity logs, commands and analysis](../../../../../results/px1-exclusive-wait-flags-20261010a).
Image read in place; temporary module/initramfs removed; no whole-image batch.
[Full record, command and follow-up](../../../../../archive/history/2026-10-10-proto-exclusive-wait-flags-rounds.md).
[Flags lesson](../../../../../archive/lessons/px1-exclusive-wait-flags.md).
[Preservation audit](../../../../../results/docs-cleanup-exclusive-wait-flags-20261010.tar.gz).
