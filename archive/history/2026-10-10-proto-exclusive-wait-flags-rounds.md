# Exclusive wait flags — retained report

Commands retain their original repository working-directory context.

## Original README

# Rebuilt wait entries and the exclusive wake budget

**Question.** Does rebuilding an exclusive wait entry with default flags
make a wakeup limited to one exclusive waiter wake two sleeping tasks?

**Setup.** Native GPL module in four-vCPU SMP KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2.
Three kernel threads enroll sequentially with `prepare_to_wait_exclusive`
and sleep for a shared readiness condition. Confirm each is descheduled in
`TASK_UNINTERRUPTIBLE` before enrolling the next. Custom callbacks count
old/new invocations and successful `default_wake_function` returns.

Run eight cases each with unchanged entries, a default-flags replacement,
and a flags-preserving replacement. Initialize the replacement entry with
`init_waitqueue_func_entry`, explicitly initialize its list links, and retain
the task pointer. Swap it for task 0's old entry with `list_replace_init`
under the queue lock. Publish its address to the sleeper, which uses it for
`finish_wait` after waking, and clear the detached old callback/task fields.
Only the flags policy differs between replacement cases. Queue order remains
0,1,2; both code bodies remain mapped and no wake occurs during replacement.

Publish readiness and call `wake_up`, which requests one exclusive wake.
Count successful wakes, completed tasks and task resumes, and confirm the
remaining tasks are still descheduled. Finally call `wake_up_all`, join all
tasks and clear registration pointers. Readiness stays true throughout;
there is no contested resource or sleeping-frame restart in this setup.

**Result.** All 24 cases passed and unloaded without warnings. `wake_up`
returned **1 in every case**, while the default-flags replacement woke and
completed **two tasks** in each of its eight cases. The replacement callback
woke task 0; the next old callback woke task 1. Task 2 stayed asleep until
cleanup. Unchanged and flags-preserving cases woke only task 0 initially.
All 72 tasks eventually resumed once; every queue ended empty.

| Sequence | Task 0's flags before wake | First tasks released | Readiness publication to first-task completions |
|---|---|---|---:|
| Unchanged | Exclusive | 0 | 29.58–103.26 μs |
| Replacement with default flags | Non-exclusive | 0 and 1 | 43.81–136.12 μs |
| Replacement retaining flags | Exclusive | 0 | 24.79–211.09 μs |

The locked replacement measured 50–240 ns with default flags and 50–270 ns
with preserved flags. This includes clock overhead and excludes initialization
of the new entry. Completion times include scheduling and are measured until
both first tasks finish in the extra-wake case. They are neither comparable
single-task latency estimates nor latency bounds or ordinary-call costs.

**What it teaches.** Queue position, callback and task identity do not fully
describe a wait registration. The initializer clears `WQ_FLAG_EXCLUSIVE`;
without retaining that flag, a successful wake of the rebuilt entry does not
spend the exclusive budget, so traversal wakes the next exclusive task too.
The wake return value counts exclusive wakes rather than all tasks released.
Keeping the flag preserved the original selection in these controlled cases.

This native diagnostic tests a deliberately omitted registration field.
It does not establish resource corruption, arbitrary flag-copy safety,
in-flight callback handling, frame migration, individual code unloading,
general wait-queue correctness or eBPF admission.

**Raw.** `results/px1-exclusive-wait-flags-20261010a/`: compressed console,
build and compiler/QEMU logs, `commands.json`, `summary.txt`, `analysis.json`.
The existing image was read in place; temporary module and initramfs files
were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/exclusive-wait-flags \
  --out results/px1-exclusive-wait-flags-new
```

Follow-up question: can a pending timer retain its deadline across callback
and payload replacement without an early or missing expiry?
