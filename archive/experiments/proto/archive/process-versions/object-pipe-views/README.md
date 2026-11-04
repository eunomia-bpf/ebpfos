# Two concurrent processes and object-bound pipe operations

**Question.** Can two pipe algorithms and private layouts run concurrently,
with objects retaining their creator's operations across a task-view change
and descriptor inheritance?

**Setup.** Native GPL module plus C++ client in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0. A small misc device creates a
bounded byte queue: view A uses a circular buffer; B uses a shifting linear
buffer, with different member offsets. The prototype uses process names to
select creation views and Linux `file->f_op` to bind every object's read/write
implementation. Two forked processes each perform 10,000 256-byte roundtrips
on their own object after a start barrier. A B task also operates on an
inherited A descriptor. Halfway through its loop, A changes its creation
view to B: its next object uses B, while its existing object continues on A.
Every byte is compared. Close all descriptors and unload the module.

**Result.** 20,002 ring and 20,000 linear operations; zero byte mismatches,
wrong-layout accesses or remaining objects. Workload durations: A 26.72 ms,
B 15.46 ms; intervals overlapped by 9.02 ms. Inherited A descriptor retained
A in a B task; view change affected new creation and preserved the old
object's binding. Module removal succeeded without warnings.

**What it teaches.** Binding at object creation protects private layout even
when the current task selects another implementation. Binding at every
operation by current task alone would be incorrect for passed/inherited
objects. Reference ownership is part of rebinding: `replace_fops` consumes
the existing reference but does not acquire the replacement reference.
This is a native bounded queue prototype, not unmodified `fs/pipe.c`, full
POSIX pipe semantics, an actual task-view runtime or an eBPF kernel.

**Raw.** `results/px1-pipe-views-20261010c/`: compressed console/build logs,
commands and summary. `20261010b` preserves the initial module-reference
warnings and unload Oops; `20261010a` preserves a build failure using removed
`no_llseek` (correct source calls `nonseekable_open`).

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe archive/experiments/proto/archive/process-versions/object-pipe-views --out results/px1-pipe-views-new
```
