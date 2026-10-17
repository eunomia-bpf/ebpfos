# Periodic timer rollback — retained report

Commands retain their original repository working-directory context.

## Original README

# Periodic timer rollback and unread expiries

**Question.** Can aborting a periodic timer migration restore the old phase
and accumulated expiry count after several deadlines have passed?

**Setup.** Native C++17 process in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2.
Two real monotonic timerfds share a 100 ms phase. Leave one unread as the
Linux reference; read the component's initial count. Wait 350 ms to accumulate
three unread expiries, then query its schedule with `timerfd_gettime`.
Recover the next absolute deadline from the known phase and check it lies
within the query's clock bracket. The schedule contains no expiry count.

Compare three abort policies: retain the timer registration; disarm and
restore only the schedule; or read and retain the unread count before
disarming, then restore the schedule. Each uses the same old descriptor
throughout. Candidate fields are written into a reordered, unpublished
struct, with failure injected after one, two or three retained-field writes
(ID, count, deadline), four repetitions per position. Include a 10 ms hold
after the first candidate write. Discard the candidate and check the old
checkpoint's fields remain intact. No candidate code or timer is published.

For disarmed policies, rearm the saved absolute deadline and interval on the
old descriptor before its next deadline. Read the resumed timer and reference
within one original period, rejecting a boundary-crossing comparison. Add
the resumed count to the old retained count; close both descriptors. Migration
is manual, not BTF-generated. Checkpoints are taken after any deliberate drain,
so their count includes the source progress it transferred.

**Result.** All 36 cases passed, including all 12 negative controls.
Each negative lost exactly three unread expiries even though the checked old
fields, descriptor and restored phase stayed intact. Both positive policies
matched Linux at every failure position.

| Abort policy | Cases | Unread count saved | Prepared timer readable | Reported total | Linux total |
|---|---:|---:|---|---:|---:|
| Retain registration | 12 | 0, stays inside timerfd | Yes | 4 | 4 |
| Restore schedule only | 12 | 0, cleared by disarm | No | 2 | 5 |
| Save count, disarm, restore schedule | 12 | 3 | No | 5 | 5 |

The retained-timer comparison occurs before the next deadline. Rearmed-timer
reads wait for that deadline, so their reference total is five. Draining moves
the unread three into the old count; it does not publish them twice. No timer
descriptor remained owned after any case.

Disarming took 680–1,420 ns. Preparation through abort/rearm measured
10.12–10.34 ms for the disarmed policies, including the forced 10 ms hold;
retaining the registration measured 10.12–10.36 ms. These intervals exclude
the 350 ms backlog warmup and the subsequent wait for expiry. They include
clock, scheduling and syscall costs and establish no latency bound.

**What it teaches.** A schedule snapshot is not a complete timer-state
snapshot. `timerfd_gettime` can advance a periodic timer and account for
overruns internally, but returns only the interval and remaining time.
`timerfd_settime`, including disarm, clears the unread count. Restoring the
schedule on the same object therefore does not restore those pending
notifications. Retaining the registration, or transferring the unread count
before disarm, preserved this source behavior across the injected aborts.

This tests Linux timer objects managed by a native process. It does not
replace kernel code or prove rollback for arbitrary timers, concurrent readers,
callbacks in flight, a deadline crossing during the disarmed interval,
clock changes, sleeping-frame restart, individual code retirement or eBPF
admission. No general rule to drain every timer source is established.

**Raw.** `results/px1-periodic-timer-rollback-20261010a/`: compressed console,
build and compiler/QEMU logs, `commands.json`, `summary.txt`, `analysis.json`.
The existing image was read in place; temporary executable/initramfs files
were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/runtime/periodic-timer-rollback \
  --out results/px1-periodic-timer-rollback-new
```

Follow-up question: does replacing a timer registration behind an epoll
watch retain the waiting process's next notification and descriptor identity?
