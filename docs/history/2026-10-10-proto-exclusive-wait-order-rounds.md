# Exclusive-wait ordering prototype — retained report

Commands retain their original repository working-directory context.


## Original README

# Replacement and exclusive wait order

**Question.** Does removing and re-adding an exclusive wait entry change
which already sleeping task receives a wakeup limited to one waiter?

**Setup.** Native GPL module in four-vCPU SMP KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2.
Enroll three kernel threads sequentially using `prepare_to_wait_exclusive`.
Each waits in `TASK_UNINTERRUPTIBLE` for a shared resource count, consuming
one with `atomic_dec_if_positive`. Confirm each thread has left its CPU before
enrolling the next, giving initial queue order 0,1,2. Old/new callbacks count
invocations and use Linux's `default_wake_function`.

Run eight repetitions of each sequence:

- Leave entries unchanged.
- Change task 0's callback, remove its entry and append it to the tail.
- Change task 0's callback while keeping its entry linked in place.

Both replacement sequences hold the queue lock throughout; the tail insertion
uses the same internal list operation as `add_wait_queue_exclusive`. Preserve
the exclusive flag in both. No wakeup occurs during replacement. Record queue
order, supply one resource, call `wake_up` with its one-exclusive-waiter budget,
then verify the selected task finished and both others remain descheduled with
zero callbacks, resumes or resources consumed. Supply two more resources,
call `wake_up_all`, and join all three tasks. Clear their callback/task pointers.

**Result.** All 24 cases passed and the module unloaded without warnings.
Each first wake ran exactly one callback and consumed exactly one resource.
Every task eventually resumed once and consumed one resource; every queue
was empty after cleanup.

| Sequence | Queue order before wake | First recipient, all 8 cases | First resource publication to task completion |
|---|---|---|---:|
| Unchanged | 0,1,2 | Task 0, old callback | 29.43–138.14 μs |
| Remove and append | 1,2,0 | Task 1, old callback | 29.83–106.42 μs |
| Rebind linked entry | 0,1,2 | Task 0, new callback | 30.38–56.54 μs |

The locked replacement measured 50–290 ns for removal/append and 50–70 ns
for linked callback replacement. Both include clock overhead. Completion
times include scheduling and resource consumption, not task joining. These
small repeated samples establish no latency bound or ordinary-call cost.

**What it teaches.** Preserving membership, exclusivity and synchronization
still does not preserve queue position. Linux scans entries in list order and
stops after the first successful exclusive wake for a budget of one. Appending
a replaced entry postpones that task's access to the next resource even with
no notification gap. Updating only the linked callback preserves that local
order in these cases. This is an observed queue selection effect, not a claim
that Linux promises global FIFO scheduling or resource acquisition.

Both native code bodies remain mapped. This does not restart sleeping frames,
test concurrent wakers during replacement, priority waiters, callback failure,
entry storage migration, starvation, individual code unloading or eBPF admission.

**Raw.** `results/px1-exclusive-wait-order-20261010a/`: compressed console,
build and compiler/QEMU logs, `commands.json`, `summary.txt`, `analysis.json`.
The existing kernel image was read in place. Temporary module and initramfs
files were removed; no whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/exclusive-wait-order \
  --out results/px1-exclusive-wait-order-new
```

Follow-up question: does rebuilding an exclusive entry with default flags
let a wakeup limited to one exclusive waiter start two sleeping tasks?
