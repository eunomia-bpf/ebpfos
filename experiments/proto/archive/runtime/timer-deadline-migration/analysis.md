# Pending timer deadline across replacement

**Native diagnostic; zero eBPF admission credit.** Four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2;
high-resolution timers configured. Arm a one-shot absolute `CLOCK_MONOTONIC`
deadline 200 ms ahead. Old/new callbacks check retained ID/value fields in
different layouts; the new layout also checks a declared default. Migration is manual.

Eight cases per policy. After 30 ms, save expiry and require `hrtimer_cancel`
to remove pending work before any old callback. Transfer fields to a separately
initialized timer; poison old fields/clear callback; never copy timer links.
Pause 20 ms for future deadlines or 200 ms for overdue ones, then rearm.
The skip control waits 20 ms without arming before an explicit repair.
Callbacks return `HRTIMER_NORESTART`; final cancellation joins their returns.

| Policy | Expiry result, all eight cases |
|---|---|
| Unchanged | 36.41–156.90 µs after original deadline |
| Restart full timeout | Deadline moves 51.21–52.17 ms; callback 51.33–52.31 ms after original deadline |
| Keep future deadline | Deadline unchanged; callback 47.97–167.85 µs late |
| Keep overdue deadline | Callback 32.41–37.31 ms late, 24.75–48.68 µs after rearm |
| Skip overdue timer | No callback/active new timer for 20.85–21.02 ms; repair delivers once 21.67–42.82 µs after rearm |

All 40 cases pass without warnings. Every callback occurs on/after its armed
deadline: eight old and 32 new, exactly one per case including repairs.
Fields/defaults match; cleanup leaves both timers inactive/callbacks NULL.
Pending cancellation takes 140–850 ns including clock overhead. Cancel/rearm
takes 20.86–21.15 ms for future and 202.12–206.28 ms for overdue delivery;
skip/repair takes 221.97–226.16 ms. Forced pauses dominate; no latency guarantee
or ordinary-call cost follows.

Absolute expiry and the pending event are live registration state. Restarting
the timeout extends the wait; overdue notification still needs delivery.
Keeping a deadline cannot preserve timely delivery across a long pause.

**Open:** both native bodies stay mapped; concurrent producers, in-flight old
callbacks, periodic rearming/missed-expiry counts, clock changes, rollback,
general migration, code unloading and eBPF admission remain untested.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native deadline-state preservation control | 0 | Expected timestamps/fields/counts checked; eBPF comparison unrun |

[Raw console/build/identity logs, commands and analysis](../../../../../results/px1-timer-deadline-20261010a).
Image read in place; temporary module/initramfs removed; no whole-image batch.
[Full record and command](../../../../../archive/history/2026-10-10-proto-timer-deadline-migration-rounds.md).
[Deadline-state lesson](../../../../../archive/lessons/timer-lifetime-and-deadlines.md#px1-timer-deadline-state).
[Preservation audit](../../../../../results/docs-cleanup-timer-deadline-migration-20261010.tar.gz).
