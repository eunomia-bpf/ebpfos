# Periodic timer rollback and unread expiries

**Native process diagnostic; zero eBPF admission credit.** C++17 in four-vCPU
KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2.
Two monotonic timerfds share a 100 ms phase. Leave the reference unread;
read/retain the component's initial count, pause 350 ms to accumulate three
expiries, then query `timerfd_gettime`. Recover its next absolute deadline
from the known phase and check the query's clock bracket; schedule omits count.

Retain registration, restore schedule only, or save unread count before
disarm/restore. Keep the same old descriptor. Manually write reordered,
unpublished candidate fields (ID/count/deadline), injecting failure after
one/two/three writes, four repetitions per position, with a 10 ms hold after
the first write. Discard candidate; old checkpoint fields must stay intact.
No candidate code/timer is published. Checkpoints follow any deliberate drain.

Rearm saved absolute deadline/interval before the next deadline. Compare
resumed/reference reads within one original period; reject boundary-crossing
observations. Add resumed expiry count to retained count; close both descriptors.

| Abort policy | Cases | Unread count saved | Prepared timer readable | Reported total | Linux total |
|---|---:|---:|---|---:|---:|
| Retain registration | 12 | 0, remains inside timerfd | Yes | 4 | 4 |
| Restore schedule only | 12 | 0, cleared by disarm | No | 2 | 5 |
| Save count, disarm, restore schedule | 12 | 3 | No | 5 | 5 |

All 36 cases pass, including 12 negatives losing exactly three unread expiries
despite intact fields/descriptor/phase. Both positives match at every failure
position. Retained comparisons precede the next deadline; rearmed reads wait
for it, giving reference five. Draining transfers three expiries once;
no descriptors remain owned.
Disarm: 680–1,420 ns. Preparation through abort/rearm: 10.12–10.34 ms disarmed,
10.12–10.36 ms retained, including forced hold; excludes backlog/wait for expiry.
Clock/scheduling/syscall costs included; no latency bound follows.

A schedule is not complete timer state. `timerfd_gettime` can forward periodic
expiry/account overruns internally but returns interval/time remaining.
`timerfd_settime`, including disarm, clears unread count; restoring schedule
on the same object cannot restore pending notifications.

**Open:** kernel-code replacement, arbitrary timer rollback, concurrent readers,
in-flight callbacks, deadline crossing while disarmed, clock changes,
sleeping-frame restart, code retirement and eBPF admission remain untested.
This supplies no general instruction to drain every timer source.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native timerfd abort-state control | 0 | Positive totals match unread Linux reference; negative loses three |

[Raw console/build/identity logs, commands and analysis](../../../../../results/px1-periodic-timer-rollback-20261010a).
Image read in place; temporary executable/initramfs removed; no whole-image batch.
[Full record, command and epoll follow-up](../../../../../archive/history/2026-10-10-proto-periodic-timer-rollback-rounds.md).
[Unread-count lesson](../../../../../archive/lessons/timer-lifetime-and-deadlines.md#px1-timer-disarm-unread-count).
[Preservation audit](../../../../../results/docs-cleanup-periodic-timer-rollback-20261010.tar.gz).
