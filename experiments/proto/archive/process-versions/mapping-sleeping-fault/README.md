# Unmap waits behind a sleeping original file fault

**Question:** Does unmapping a file wait for an in-flight original fault
before closing its VMA, and how long can that sleeping fault extend the wait?

**Setup:** A native get_user read faults on page 0 or 2 of a three-page shared
file mapping. Its original fault method sleeps on a completion while retaining
the normal mmap read lock. Another thread invokes a native ioctl wrapping
vm_munmap; a kernel timer releases the fault after 10 or 40 ms. Compare with
prefaulted mappings whose reads finish before unmap. Two original layouts,
two page states, two offsets, two holds and two repetitions give 32 KVM cases.
The reader descriptor is closed beforehand; its VMA retains the original file.

**Result:** All 32 passed. At every cold timer wake there was still one
reader/VMA and no completed fault or close. Fault completion preceded close.
Native unmap body spans were 10.133–10.306 ms for 10 ms holds and
40.182–42.801 ms for 40 ms holds; warm controls took 5.65–64.67 µs.
All reads returned original values in this run. All 32 objects and 96 pages
were freed, with 64 faults, balanced VMA opens/closes and no early close.

**What it teaches:** On this fault path, teardown inherits the wait for the
mmap read lock; descriptor closure does not make a sleeping callback
quiescent. Restarting a sleeping callback cannot simply abandon its lock or
its outstanding caller. This fixture returns normally without dropping the
lock or returning VM_FAULT_RETRY. It does not establish behavior for retry
faults, per-VMA user faults or actual code retirement. Timings are controlled
waits, not latency bounds or isolated syscall costs.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mapping-sleeping-fault.md).
Raw: [`results/px1-mapping-sleeping-fault-20261010a/`](../../../../../results/px1-mapping-sleeping-fault-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-sleeping-fault --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-sleeping-fault/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-sleeping-fault/measurements.csv
```

Next question: when an original fault drops the mmap read lock before a
sleep and returns VM_FAULT_RETRY, can unmap close its VMA while the callback
is still running, and which ownership keeps the callback's state live?
