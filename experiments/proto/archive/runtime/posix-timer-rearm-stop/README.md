# A running callback can undo timer disarming

**Question:** can a callback rearm its disarmed timer during removal, and
what ordering prevents an armed timer from surviving the stop attempt?

**Setup:** native C++17 and static glibc 2.39 in four-vCPU KVM. A one-shot
timer starts a callback, which sleeps at a confirmed futex wait before
rearming for 200 ms. Compare disarming first, draining first, a stale stop
flag check, and serialized stop/rearm with each side acquiring the mutex
first. Six cases per policy. Keep the handle valid until its rearming call
exits; delete every timer at final cleanup.

**Result:** all 30 cases completed; 42 callback entries, completions and
thread exits, with retained payload tags. Disarming first and the stale
flag policy each rearmed and delivered a second callback in 6/6 cases.
Draining first and both serialized orders left the timer disarmed, with
zero second callbacks observed in each six-case group. Uncontended stop
actions took 0.900–2.320 us including clocks; a remover waiting behind
the callback's mutex took 5.430–7.208 ms, including a deliberate 5 ms hold.

**What it teaches:** disarming current work does not close its producer's
rearm path. A flag checked before a wait cannot authorize a later rearm
after removal starts. [Lesson](../../../../../archive/lessons/timer-lifetime-and-deadlines.md#px1-timer-rearm-after-disarm).

[Analysis](analysis.md) cites
[the compressed raw run](../../../../../results/px1-posix-timer-rearm-stop-20261010a).
The adjacent [30-row CSV](measurements.csv) is 3,831 bytes. No serial
repairs were needed. Raw retained; existing image read in place; no
whole-image batch, eBPF execution, BTF migration or code reclamation.
The stop action is disarming a valid timer, not deleting a handle and then
using it. Absence of a second callback is a bounded observation.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/runtime/posix-timer-rearm-stop \
  --out results/px1-posix-timer-rearm-stop-REPEAT
python3 experiments/proto/archive/runtime/posix-timer-rearm-stop/extract.py \
  results/px1-posix-timer-rearm-stop-REPEAT --csv /tmp/rearm-stop-REPEAT.csv
```

Publish a repeat's analysis and CSV before deleting its raw output.

**Next question:** which kernel timer removal operation also prevents a
running or queued callback from rearming it, and what does that operation
wait for?
