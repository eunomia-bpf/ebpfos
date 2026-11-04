# Pending POSIX timer notifications at removal

**Question:** does deleting a timer remove its already-pending signal, or can
notification state and data survive the registration's removal?

**Setup:** native C++17 in four-vCPU KVM. Block two real-time signals, arm
one-shot POSIX timers, and confirm both signals pending before changing one
timer. Compare retaining, deleting, disarming, reading through signalfd,
adding an unrelated signal, and creating a replacement timer. Each case has
an untouched timer/reference notification; six repetitions per policy.

**Result:** all 36 cases completed; 78 timers deleted and all descriptors
closed. Deletion/disarming suppressed the old notification, but the pending
bit and poll readiness remained until a read discarded it. That read returned
`EAGAIN` when no other notification existed. Unrelated queued signals and
replacement timer signals delivered their own payloads. Delete timings were
0.630–5.200 us including clocks; this is not a complete retirement pause.

**What it teaches:** registration removal, observable readiness, signal
delivery and storage lifetime are separate states. An inverse must preserve
Linux's deferred invalidation and unrelated notifications.
[Lesson](../../../../../archive/lessons/timer-lifetime-and-deadlines.md#px1-posix-timer-pending-invalidation).

[Committed analysis](analysis.md) cites
[the compressed raw run](../../../../../results/px1-posix-timer-pending-20261010a)
and explains three exact serial repairs. Its adjacent
[CSV extract](measurements.csv) contains every case's counts and timings
(3,224 bytes). Raw logs remain retained; image read in place; no whole-image
batch, eBPF admission, BTF migration or code/storage reclamation.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/runtime/posix-timer-pending \
  --out results/px1-posix-timer-pending-REPEAT
python3 experiments/proto/archive/runtime/posix-timer-pending/extract.py \
  results/px1-posix-timer-pending-REPEAT --csv /tmp/posix-timer-REPEAT.csv
```

Publish a repeat's analysis and CSV before deleting its raw logs. The extractor
rejects unknown record interruptions instead of silently omitting cases.

**Next question:** can a `SIGEV_THREAD` callback that has already started
outlive `timer_delete`, and which state must survive its execution?
