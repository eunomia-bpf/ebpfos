# One periodic timer, several running callbacks

**Question:** can a periodic `SIGEV_THREAD` timer leave several running
callbacks after one deletion, and how must removal account for each one?

**Setup:** native C++17 with static glibc 2.39 in four-vCPU KVM. Arm a
one-shot control or a 10 ms periodic timer. Confirm one or at least three
distinct callback threads asleep at the exact futex address before deletion
or disarming. Hold them for 5 ms; one policy releases a single callback,
observes its exit, then checks the others still blocked after another 5 ms.
Six cases per policy; all payloads stay allocated until process exit.

**Result:** 24 cases, 24 successful timer deletions, 60 callback entries,
completions and observed thread exits. Every periodic case had three
simultaneously sleeping callbacks, all surviving the stop action. Releasing
one left two blocked in all six staged cases. Every callback retained its
original version marker and payload tag. Periodic deletion took
2.020–10.630 us including clocks; callbacks held by this test required
5.422–11.051 ms from action return to the last observed thread exit.

**What it teaches:** one recorded registration can have several active
invocations. Undoing the registration or observing one completion does not
drain the other calls. [Lesson](../../../../../archive/lessons/px1-periodic-callback-multiplicity.md).

[Analysis](analysis.md) cites
[the compressed raw run](../../../../../results/px1-posix-timer-periodic-callbacks-20261010a).
Adjacent CSV extracts contain [24 cases](measurements.csv) (1,852 bytes)
and [60 invocations](callbacks.csv) (3,998 bytes). No serial repairs were
needed. Raw retained; existing image read in place; no whole-image batch,
eBPF admission, migration, restart or code reclamation.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/runtime/posix-timer-periodic-callbacks \
  --out results/px1-posix-timer-periodic-callbacks-REPEAT
python3 experiments/proto/archive/runtime/posix-timer-periodic-callbacks/extract.py \
  results/px1-posix-timer-periodic-callbacks-REPEAT \
  --csv /tmp/periodic-REPEAT.csv --callbacks-csv /tmp/callbacks-REPEAT.csv
```

Publish each repeat's analysis and CSV extracts before deleting raw output.
The extractor rejects incomplete records and missing invocations.

**Next question:** can a running timer callback rearm its disarmed timer
during removal, and what ordering prevents the registration from surviving
the attempted inverse?
