# Periodic timer count — retained report

Commands retain their original repository working-directory context.

## Original README

# Periodic timer phase and missed-expiry counts

**Question.** If replacement crosses several periodic deadlines, does
restoring the phase preserve Linux's missed-expiry count?

**Setup.** Small native C++17 process in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2.
Use real `CLOCK_MONOTONIC` timerfds with 100 ms periods and identical absolute
first deadlines. One timer stays unread as the native Linux reference.
Read the component timer's first expiry count, retain it and compute its
next absolute deadline. Pause for 350 ms, crossing three more deadlines.

Eight cases per policy:

- Retain the original timer; add its next read's count to the first count.
- Close it, manually transfer fields into a reordered state struct, create
  a new timer starting one interval from now, and add its read's count.
- Replace it at the retained next deadline, but count the next notification
  as one expiry regardless of the read's value.
- Replace it at the retained deadline and add the entire read's expiry count.

Both replacement forms retain the prior count and object ID plus a declared
default; old fields are cleared after transfer. State transfer is manual,
not BTF-generated. The negative restart chooses an explicit new absolute
deadline `now + period`, making its phase shift measurable. After resumption,
read both timers. Bracket those reads with monotonic timestamps and require
them to occupy the same original period, so different observation times do
not explain a count difference. Close every descriptor after each case.

**Result.** All 32 cases passed. The first read counted one expiry each.

| Policy | Next read's expiry count | Total reported | Linux reference at comparison | Lost per case |
|---|---:|---:|---:|---:|
| Retain timer | 3 | 4 | 4 | 0 |
| Restart interval | 1 | 2 | 5 | 3 |
| Retain phase, count notification | 3, treated as 1 | 2 | 4 | 2 |
| Retain phase, count expiries | 3 | 4 | 4 | 0 |

Restarting also shifted phase by 50.36–50.80 ms modulo the 100 ms period;
its first resumed read waited another interval, so its reference had reached
five expiries. Both positive policies matched the reference in all eight
cases. Retained ID/count/deadline/default fields matched and no descriptor
remained owned after any case.

The pause measured 350.17–350.44 ms. Close through new arm, including that
pause, took 350.21–350.53 ms; closing the old timer took 3.26–17.12 μs.
These include system-call, clock and scheduling costs. They do not establish
latency bounds or the cost of ordinary compiled component calls.

**What it teaches.** A readiness notification is not an expiry count.
Restoring phase recovers the missed deadlines here, but dropping the count
returned by Linux still loses two expiries. A recreated interval discards
both the missed deadlines and the original phase. In this source behavior,
the retained count, next deadline and period together describe progress.
Linux's `timerfd_read_iter` forwards the timer and includes missed periods
in the returned count; the experiment observes that behavior through reads.

This is a native process managing Linux timer objects, not replacement of
kernel code. It tests neither executing callbacks, sleeping-frame restart,
concurrent readers/producers, signal delivery, clock changes, rollback nor
eBPF admission. No claim is made that every periodic Linux timer counts
missed periods this way. Both native algorithms remain in the executable.

**Raw.** `results/px1-periodic-timer-count-20261010a/`: compressed console,
build and compiler/QEMU logs, `commands.json`, `summary.txt`, `analysis.json`.
A kernel stack-depth notice split the final case's record; analysis joins
the two retained fragments after removing that exact notice from its parsing
view. The raw console is unchanged. The existing image was read in place,
temporary executable/initramfs files were removed, and no whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/runtime/periodic-timer-count \
  --out results/px1-periodic-timer-count-new
```

Follow-up question: if a failed periodic timer migration rolls back after
several deadlines, can the old phase and accumulated count resume intact?
