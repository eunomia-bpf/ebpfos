# Timer deadline migration — retained report

Commands retain their original repository working-directory context.

## Original README

# Pending timer deadline across replacement

**Question.** Can a pending timer retain its deadline across callback and
payload replacement without an early or missing expiry?

**Setup.** Native GPL module in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2.
High-resolution timers are configured. Arm a one-shot `CLOCK_MONOTONIC`
hrtimer at an absolute deadline 200 ms ahead. The old/new callbacks read
different object layouts and check retained ID/value fields; the new layout
also checks a declared default. This small field migration is manual, not
BTF-generated: the question concerns timer state, not migration generation.

Eight cases per sequence: unchanged; restart the full relative timeout;
retain the absolute deadline while still future; retain it after it passes;
or deliberately skip an overdue timer. For replacement, wait 30 ms, save
the expiry, and require `hrtimer_cancel` to remove the still-pending timer
without an old callback having run. Transfer the fields into a separately
initialized new timer object, poison old payload fields, and clear the old
callback. Never copy timer links. Force a 20 ms migration pause for future
deadlines or 200 ms for overdue deadlines, then rearm with new code.

In the skip control, observe for 20 ms without arming, then explicitly repair
by arming at the saved deadline. Every callback returns `HRTIMER_NORESTART`.
After completion, cancel both timers to join the callback's return, check
counts and fields, clear callback addresses, and unload.

**Result.** All 40 cases passed without warnings. All callback timestamps
were on or after the deadline used to arm them.
Each case delivered exactly one callback, including the explicit repairs:
eight old callbacks for unchanged timers and 32 new callbacks for replacement.
All retained fields and defaults matched. Cleanup left both timers inactive
and their callback fields NULL.

| Sequence | Effect on expiry, all eight cases |
|---|---|
| Unchanged | 36.41–156.90 μs after original deadline |
| Restart full timeout | Deadline moved 51.21–52.17 ms; callback 51.33–52.31 ms after original deadline |
| Keep future deadline | Deadline unchanged; callback 47.97–167.85 μs after original deadline |
| Keep overdue deadline | Callback 32.41–37.31 ms after original deadline, 24.75–48.68 μs after rearm |
| Skip overdue timer | No callback and no active new timer through 20.85–21.02 ms observation; repair delivered one callback 21.67–42.82 μs after rearm |

Removing the pending old timer took 140–850 ns, including clock overhead.
Cancellation through rearm took 20.86–21.15 ms for future cases and
202.12–206.28 ms for overdue delivery, dominated by the forced pauses.
The skip control's 221.97–226.16 ms also includes its observation window.
These are bounded samples, not latency guarantees or ordinary-call costs.

**What it teaches.** The absolute expiry and pending event are part of the
registration's live state. Recreating its original timeout after migration
extends the wait by elapsed time. Keeping the expiry preserves the future
deadline; if the switch passes it, delivery is necessarily late. An overdue
deadline is still a pending notification in this setup. Dropping it because
no time remains loses that notification. Rearming its past absolute deadline
delivered it once in these cases.

Both native bodies stay mapped. There are no concurrent timer producers,
in-flight old callbacks, periodic rearming, clock changes or rollback. This
does not prove general timer migration, individual code unloading or eBPF
admission, nor show that a long pause can preserve timely delivery.

**Raw.** `results/px1-timer-deadline-20261010a/`: compressed console, build
and compiler/QEMU logs, `commands.json`, `summary.txt`, `analysis.json`.
The existing image was read in place; temporary module/initramfs files were
removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/timer-deadline-migration \
  --out results/px1-timer-deadline-new
```

Follow-up question: if a periodic timer crosses several deadlines during
replacement, does resuming its phase preserve the source's missed-expiry count?
