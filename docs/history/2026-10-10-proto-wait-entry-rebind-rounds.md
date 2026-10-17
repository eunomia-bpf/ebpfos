# Wait-entry rebinding prototype — retained report

Commands retain their original repository working-directory context.


## Original README

# Rebinding a wake callback with an existing sleeper

**Question.** Can replacement of a wait-queue callback preserve a wakeup
that arrives while its task is already asleep?

**Setup.** Native GPL module in four-vCPU SMP KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. A kernel thread
uses `prepare_to_wait`, a readiness predicate, `schedule` and `finish_wait`.
Its custom old/new callbacks count invocations and use Linux's
`default_wake_function`. Confirm the task is descheduled in
`TASK_UNINTERRUPTIBLE` before replacement. Compare one negative control and
eight repetitions of each positive sequence:

- Detach its entry under the wait-queue lock, publish readiness and call
  `wake_up_all` while the entry is absent, then re-add it with new code.
- Do the same, then recheck readiness and wake the queue again if ready.
- Keep the entry linked and replace its callback under the wait-queue lock,
  then publish readiness and wake it once.

Detachment uses `list_del_init` to retain the node lifecycle required by
`finish_wait`. Wakeups in the gap are deliberately placed by the controller;
this is a controlled interleaving with a real sleeping task.

**Result.** The corrected run completed all 17 cases and unloaded without
warnings. In the negative, readiness remained true while the task stayed
asleep through a 20.23 ms observation window; neither callback had run.
An explicit repair wake then ran the new callback and released it. Both
positive sequences woke the task once in all 16 cases, with one new callback,
zero old callbacks and an empty queue after `finish_wait`.

| Sequence | Cases | Readiness publication to task join |
|---|---:|---:|
| Detach and recheck | 8 | 30.34–74.61 μs |
| Rebind linked entry | 8 | 28.07–32.90 μs |

The linked callback update under the queue lock measured 50–200 ns. These
timings include clock overhead and scheduling; the detach timing also includes
re-addition and the second wake. They do not establish latency bounds or
ordinary-call cost. Cleanup cleared the callback and task pointer after joining.

**What it teaches.** A retained condition does not automatically wake an
already sleeping task. Detaching its notification entry can lose the wakeup
even though the condition becomes permanently true. Rechecking after re-addition
recovers this level condition. Keeping the entry linked avoids this gap and
uses the queue lock to synchronize callback selection with wake traversal.

The first setup run failed before measurements: `init_waitqueue_func_entry`
did not initialize the entry's list links, and later detachment faulted through
NULL links. Adding `INIT_LIST_HEAD` before `prepare_to_wait` corrected the
setup. Its compressed crash log is retained as a failed run, not a switch result.

This native diagnostic retains both code bodies. It does not replace the
sleeping task's function or restart its frame, test exclusive waiter ordering,
transient conditions, an in-flight wake callback, arbitrary removal ownership,
layout migration, individual code unloading, or eBPF admission.

**Raw.** Passing run: `results/px1-wait-rebind-20261010b/`, with compressed
console/build/identity logs, `commands.json`, `summary.txt` and `analysis.json`.
Failed setup: `results/px1-wait-rebind-20261010a/`, with the same raw log types
and `failure.json`. The existing image was read in place; temporary module and
initramfs files were removed.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/wait-entry-rebind \
  --out results/px1-wait-rebind-new
```

Follow-up question: does removing and re-adding an exclusive waiter change
which sleeping task receives a wakeup with a one-waiter budget?
