# A retry fault can outlive its original VMA

**Question:** When an original file fault drops mmap's read lock before a
sleep and returns VM_FAULT_RETRY, can unmap close its VMA while the callback
is still running, and which ownership keeps its state live?

**Setup:** A native get_user load enters an original fault on page 0 or 2 of
a three-page shared file mapping. Compare a callback retaining mmap's read
lock with one taking get_file before unlocking. Another thread invokes
vm_munmap through a native ioctl. The retry case remains asleep for 10/40 ms
after unmap returns, then validates the pinned original file without using
the removed VMA. The locked control uses a release timer while unmap waits.
Two layouts, two lock modes, two offsets, two holds and two repetitions give
32 KVM cases. Reader descriptors are closed before the fault starts.

**Result:** All 32 passed. Every retry case closed its VMA with its callback
still asleep; the pin retained one reader and one file reference. The resumed
callback validated original file state with zero VMAs, then returned
VM_FAULT_RETRY. All sixteen native loads returned EFAULT for the hole.
Retry-case unmap bodies took 7.69–20.95 µs. Locked controls completed their
faults before close and took 10.179–10.570 ms or 40.248–40.644 ms.
All 32 objects and 96 pages were freed; all sixteen file pins were put.

**What it teaches:** Final VMA close is not callback quiescence when a fault
has dropped its lock. A referenced file retains different state from a VMA;
the callback must stop using that VMA, finish its original work, and ask the
caller to find the mapping again. This native control tests no eBPF switch,
restart transformation or old-code reclamation. Times include controlled
waits and instrumentation and are not latency bounds.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mapping-retry-fault.md).
Raw: [`results/px1-mapping-retry-fault-20261010a/`](../../../../../results/px1-mapping-retry-fault-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-retry-fault --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-retry-fault/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-retry-fault/measurements.csv
```

Next question: if the freed address is remapped to a different object while
the original retry callback sleeps, does native retry use the new file's
methods and layout or the original pinned file?
