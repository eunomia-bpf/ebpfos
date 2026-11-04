# Signal restart re-enters the inherited object's read method

**Question:** Does `SA_RESTART` preserve an inherited reader's object binding
across a creation-view change, and does an unrestarted read remove its waiter?

**Setup:** Extend the preceding native ring/linear pipe-like device with read
entry and interruption counters. A child using the opposite creation selector
sleeps on an inherited old object. Parent changes selector, checks a new object's
roundtrip and sends `SIGUSR1`. Compare `SA_RESTART` off/on, six cases per layout
and policy, in real four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.
Hold the unrestarted child before its explicit retry to inspect waiter cleanup.
Then deliver 32 bytes and close the last writer to wake EOF.

**Result:** All 24 cases passed. Every first wait returned kernel
`-ERESTARTSYS`. Without restart, all 12 reads exposed `EINTR`, with no remaining
waiter before retry. With restart, all 12 automatically entered the read method
again and registered one new waiter without exposing `EINTR`. Both paths kept
the original object's operations, returned matching bytes and then EOF. All
48 objects were freed; module unload succeeded with no wrong-layout access.

**What it teaches:** Linux signal restart is a new kernel-method entry after
unwinding an interrupted wait, governed by the signal action. Automatically
restarting every interrupted component entry would erase observable `EINTR`.
A restarted call still follows its inherited object's binding in this setup.
Task names are a diagnostic creation selector; no actual kernel-view runtime,
compiled eBPF, code replacement or state migration was tested.

[Analysis](analysis.md), [24-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-pipe-signal-restart.md).
Raw: [`results/px1-pipe-signal-restart-20261010a/`](../../../../../results/px1-pipe-signal-restart-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-signal-restart --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/pipe-signal-restart/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/pipe-signal-restart/measurements.csv
```

Next question: if a signal handler replaces the reader fd with `dup2` before
`SA_RESTART` resumes the syscall, does the new entry bind the replacement object
rather than the object on which the original read slept?
