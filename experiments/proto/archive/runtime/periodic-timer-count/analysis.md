# Periodic timer phase and missed-expiry counts

**Native process diagnostic; zero eBPF admission credit.** C++17 process in
four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
GCC 13.3.0, QEMU 8.2.2. Real `CLOCK_MONOTONIC` timerfds have identical absolute
first deadlines and 100 ms periods. Leave a reference unread; read/retain the
component's first expiry and next deadline, then pause 350 ms across three deadlines.

Eight cases per policy. Retain the original timer or close/recreate with
manually reordered state retaining ID/prior count/default and clearing old
fields. Restart chooses `now + period`; phase-preserving policies rearm at
the saved next deadline. Bracket final reads with monotonic timestamps and
require the same original period, excluding observation-time count differences.
Close every descriptor.

| Policy | Next read's expiries | Total reported | Linux reference | Lost per case |
|---|---:|---:|---:|---:|
| Retain timer | 3 | 4 | 4 | 0 |
| Restart interval | 1 | 2 | 5 | 3 |
| Retain phase, count notification | 3, treated as 1 | 2 | 4 | 2 |
| Retain phase, count expiries | 3 | 4 | 4 | 0 |

All 32 cases pass; first reads count one expiry each. Restart shifts phase
50.36–50.80 ms modulo 100 ms; waiting another interval lets its reference reach
five. Both positive policies match in eight cases each. ID/count/deadline/default
fields match; no owned descriptors remain.
Pause: 350.17–350.44 ms. Close through rearm including pause: 350.21–350.53 ms;
old close: 3.26–17.12 µs. System-call/clock/scheduling costs are included;
no latency bound or ordinary compiled-call cost follows.

Readiness notification does not count expiries. Restoring phase recovers missed
deadlines here, but ignoring Linux's returned count loses two. Restart discards
missed periods and phase. Retained count/next deadline/period describe this
progress; `timerfd_read_iter` forwards the timer and returns missed periods.

**Open:** no kernel-code replacement, executing callbacks, sleeping-frame restart,
concurrent readers/producers, signals, clock changes, rollback or eBPF admission.
Other periodic timer semantics may differ. Both algorithms stay in the executable.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native timerfd phase/count control | 0 | Positive totals match separate unread Linux reference |

[Raw console/build/identity logs, commands and analysis](../../../../../results/px1-periodic-timer-count-20261010a).
Analysis joins a final record split by an exact kernel stack-depth notice;
the retained raw console is unchanged. Image read in place; temporary
executable/initramfs removed; no whole-image batch.
[Full record, command and rollback follow-up](../../../../../archive/history/2026-10-10-proto-periodic-timer-count-rounds.md).
[Expiry-count lesson](../../../../../archive/lessons/px1-periodic-expiry-count.md).
[Preservation audit](../../../../../results/docs-cleanup-periodic-timer-count-20261010.tar.gz).
