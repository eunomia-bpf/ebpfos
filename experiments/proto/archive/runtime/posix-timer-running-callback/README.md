# Running POSIX timer callbacks at removal

**Question:** can a started `SIGEV_THREAD` callback outlive `timer_delete`,
and which state must survive its execution?

**Setup:** native C++17 and static glibc 2.39 in four-vCPU KVM. A one-shot
timer starts a callback, which publishes its thread ID and sleeps on its own
futex. Confirm the exact sleeping syscall before deleting or disarming the
timer. Compare an already-completed callback and a replacement timer whose
new callback completes while the old one remains blocked; eight repetitions
per policy. Retain code and payload until the callback thread disappears.

**Result:** 32 cases, 40 callback entries/completions and 40 successful timer
deletions. All 24 callbacks changed while running remained blocked after the
action and resumed with their original version and payload. All eight new
callbacks completed before releasing the old one. Deleting a blocked old
timer took 1.520–6.630 us including clocks; its callback exited 5.289–7.011 ms
later, including the deliberately imposed wait and replacement setup.

**What it teaches:** undoing a timer registration does not drain an invocation
that has already entered. Its function, payload and sleeping frame still
need a lifetime through completion. Publishing a new default does not
rewrite a callback already running. [Lesson](../../../../../archive/lessons/timer-lifetime-and-deadlines.md#px1-posix-timer-running-callback).

[Analysis](analysis.md) and adjacent [32-row CSV](measurements.csv) (3,783
bytes) cite [the compressed raw run](../../../../../results/px1-posix-timer-running-callback-20261010a).
Raw retained; existing image read in place; no whole-image batch or eBPF
execution. This tests glibc's user callbacks, with no BTF migration, restart,
unmapping or actual code reclamation.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/runtime/posix-timer-running-callback \
  --out results/px1-posix-timer-running-callback-REPEAT
python3 experiments/proto/archive/runtime/posix-timer-running-callback/extract.py \
  results/px1-posix-timer-running-callback-REPEAT --csv /tmp/timer-thread-REPEAT.csv
```

Publish each repeat's analysis and CSV before deleting its raw logs. Unknown
serial interruptions fail extraction rather than silently losing records.

**Next question:** can a periodic `SIGEV_THREAD` timer leave several running
callbacks after one deletion, and how must removal account for each one?
