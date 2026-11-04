# Pending POSIX timer notifications

**Native KVM result:** deletion or disarming left stale readiness, but the
subsequent read discarded the old notification. All 36 reference timers
delivered their original tag. Replacement notifications delivered only the
fresh tag. No compiled component or retirement proof was tested.

Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, PREEMPT_DYNAMIC,
four vCPUs/512 MB, `kvm-clock`; GCC `13.3.0-6ubuntu2~24.04.1`,
C++17/O2/static/pthread; QEMU `8.2.2` (`1:8.2.2+ds-0ubuntu1.18`), KVM.
Existing image read in place.

A single-threaded probe blocks signals 38/39 and arms candidate/reference
`CLOCK_MONOTONIC` one-shot timers for 1 ms, with distinct integer payloads
and `SIGEV_SIGNAL`. Both expirations were queued and both signalfds ready
before the candidate action. Zero-time `sigtimedwait` or nonblocking
signalfd consumed notifications; no other consumer/handler ran.

| Policy | Action / read | Pending and ready after action | Old delivered | New delivered | Action median, us |
|---|---|---|---|---|---|
| 0 | Retain / signal wait | 6/6 | 6/6 | 0 | — |
| 1 | Delete / signal wait | 6/6 | 0/6 | 0 | 0.710 |
| 2 | Disarm / signal wait | 6/6 | 0/6 | 0 | 0.705 |
| 3 | Delete / signalfd | 6/6 | 0/6 | 0 | 0.710 |
| 4 | Delete, then `sigqueue` on same signal / signal wait | 6/6 | 0/6 | 6/6, `SI_QUEUE` | 0.775 |
| 5 | Delete, then create/arm replacement / signal wait | 6/6 | 0/6 | 6/6, `SI_TIMER` | 1.075 |

Policies 1–3 returned `EAGAIN`; all references returned `SI_TIMER`.
Replacement receipt was awaited up to 200 ms, not inferred from stale
readiness. Final pending bits/readiness cleared, no extra records remained;
78 timers were deleted and all descriptors closed. These are logical
removal/draining observations, not physical reclamation or old-code counts.

Measured action costs include clocks: deletion 0.630–5.200 us;
disarming 0.610–0.840 us. Stale-discard reads: signal wait
1.040–1.180 us, signalfd 1.360–6.210 us. `sigqueue` setup
1.780–284.350 us; replacement creation/arming 1.510–6.420 us;
replacement reads 1.041–1.091 ms; reference reads 0.410–0.910 us.
Outliers retained; no retirement/latency bounds.

Inspected [timer](../../../../../kernel/kernel/time/posix-timers.c),
[signal](../../../../../kernel/kernel/signal.c) and
[signalfd](../../../../../kernel/fs/signalfd.c) code explains stale readiness:
a changed sequence invalidates a queued event at delivery. Source-held
references do not measure allocation lifetimes or identify this image
with every current checkout file.

Limits: blocked synchronous process-directed one-shot signals and integer
payloads. Periodic overruns, asynchronous handlers, callbacks, freed pointers,
BTF migration and eBPF execution remain untested.

[Raw build/console/commands](../../../../../results/px1-posix-timer-pending-20261010a);
[measurements.csv](measurements.csv): 36 cases, 3,224 bytes, integer nanoseconds.
The extractor removed three exact printk strings only in its parsing view;
all records/terminal counts checked, raw unchanged.
[Serial lesson](../../../../../archive/lessons/interleaved-serial-records.md).
LF export changed no CSV values; failed CRLF check retained as
`csv-crlf-check.log.gz`. [Export lesson](../../../../../archive/lessons/csv-writer-git-whitespace.md).

[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-posix-timer-pending-rounds.md).
[Cleanup audit](../../../../../results/docs-cleanup-posix-timer-pending-20261010.tar.gz); [CSV](cleanup-posix-timer-pending.csv).
