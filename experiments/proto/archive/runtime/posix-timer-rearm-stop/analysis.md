# KVM analysis: disarming does not close a callback's rearm path

Raw evidence is retained in
[`results/px1-posix-timer-rearm-stop-20261010a/`](../../../../../results/px1-posix-timer-rearm-stop-20261010a).
`console.log.gz` records boot, all 30 cases and terminal totals;
`build.log.gz` and `commands.json` record compilation and KVM invocation.
`compiler-qemu-libc.txt.gz` records host versions; `analysis.json` contains
extracted statistics. Adjacent committed [`measurements.csv`](measurements.csv)
has 30 rows, 32 columns and 3,831 bytes. Counts/flags are integers; timings
are nanoseconds with LF line endings. The first callback's observed task
exit offset is signed, allowing an exit observed before the stop action.

One actual KVM run used QEMU 8.2.2, `-enable-kvm -cpu host -smp 4 -m 512`,
and the existing `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, read
in place. The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63
SMP PREEMPT_DYNAMIC, built October 3, 2026 with GCC 13.3.0 and GNU ld 2.42.
G++ 13.3.0 compiled the native C++17 probe using `-O2 -g -static -pthread
-Wall -Wextra -Werror`. The linked runtime reported glibc 2.39; the host
package was `2.39-0ubuntu8.6`. The guest selected `kvm-clock`; no clock
instability, warning, Oops or kernel BUG appeared. No kernel was rebuilt,
and no BPF admission or whole-image batch was run.

## Controlled interleavings

Each case creates one `CLOCK_MONOTONIC` timer with `SIGEV_THREAD` and a
relative 1 ms initial expiry. Its callback saves the case's immutable tag
`0x12340000 + index` and thread ID, then waits at its private futex gate.
The controller checks task state `S`, a futex wait operation and the exact
gate address through `/proc/self/task/<tid>/syscall` before proceeding.

The first callback can rearm that same valid timer for a relative 200 ms
one-shot. Subsequent callbacks only record their payload and return, so
they cannot create further timer events. The stop action is `timer_settime`
with a zero expiry. It leaves the timer handle valid for the studied rearm;
final `timer_delete` is performed after the first callback's task exit and
the observation window. The test never passes a deleted glibc handle back
to a timer operation.

| Policy | Order | Rearm attempts | Armed at post-call query | Second callbacks |
|---|---|---:|---:|---:|
| 0 | Disarm while callback waits; release it to rearm | 6/6 | 6/6 | 6/6 |
| 1 | Release callback, observe its exit, then disarm | 6/6 | 0/6 | 0/6 |
| 2 | Callback passes flag check, waits; set flag and disarm; release it | 6/6 | 6/6 | 6/6 |
| 3 | Publish stop flag and disarm under mutex; callback later checks under mutex | 0/6 | 0/6 | 0/6 |
| 4 | Callback holds mutex across wait and rearm; remover waits, then disarms | 6/6 | 0/6 | 0/6 |

Policy 2 deliberately caches permission before sleeping. At the later
gate release, it observes `stopping=1` but still acts on `checked_allow=1`.
All six rearms succeed, and all six timers deliver their next callback.
This is an actual stale authorization interval, not a C++ data race: the
stop flag and wait gate are atomics.

In policy 3 the callback's permission check and possible rearm share the
mutex with the remover's flag publication and disarm. The remover runs
first, so all six callbacks observe no permission and skip rearm.
In policy 4 the callback takes the mutex before publishing its readiness
and sleeping. A separate removal thread publishes its TID and attempts
the same mutex. The controller confirms that remover asleep at the exact
mutex address in a private futex wait, holds the callback another 5 ms,
then releases it. The callback rearms while owning the mutex, unlocks,
and the remover subsequently disarms. That actual contention was observed
in every case. These two controls exercise both acquisition orders; they
are not a proof of arbitrary schedules or a product switching protocol.

Immediately after each stop action, `timer_gettime` reported zero remaining
time in all 30 cases. After the first callback and the relevant stop step,
policies 0/2 reported 197.426–199.906 ms still armed; all other policies
reported zero. Thus an initial successful disarm and an empty state query
were insufficient to establish that the armed effect would stay absent.
Every timer was unarmed after the final observation window.

Each case then observes for at least 250 ms after its post-call timer query.
Policies 0/2 have two callback records; policies 1/3/4 have one. Every
observed callback retained its tag before/after execution, completed, and
had its specific task ID disappear from procfs. All 42 entries and
completions were accounted for, and all 30 timers were successfully deleted.
The six explicit removal threads in policy 4 were joined and are separate
from the callback counts. glibc's internal helper threads are not counted
or claimed retired. Case storage is static and survives until process exit.

## Timings and limits

Values are minimum / median / maximum, using `CLOCK_MONOTONIC`.
The action interval includes the stop operation and clocks; policies 3/4
also include mutex operations, and policy 4 includes time waiting for the
mutex. Waiting 5 ms is imposed by this test, not a Linux minimum.

| Policy | Stop action (us) | Callback rearm (us) |
|---|---|---|
| 0: disarm first | 0.960 / 1.310 / 2.320 | 1.870 / 2.320 / 4.660 |
| 1: drain first | 0.990 / 1.025 / 1.250 | 2.930 / 3.715 / 4.130 |
| 2: stale flag check | 0.900 / 1.260 / 2.210 | 1.660 / 1.870 / 3.520 |
| 3: serialized stop first | 1.020 / 1.745 / 2.290 | Skipped |
| 4: serialized callback first | 5430.240 / 5497.290 / 7208.490 | 2.660 / 4.035 / 6.390 |

Policy 4's lock wait itself measured 5.428 / 5.495 / 7.206 ms. For policies
0/2/3 the first callback's task exit was observed 5.347–11.874 ms after
action return, including the deliberate wait, wakeup and polling. Policy 1
observed that exit before stopping, so its signed offsets are negative;
they are order evidence, not negative operation durations. Policy 4's
first callback exit observation came 79.560–2495.800 us after stop return,
because the remover can finish disarming before callback thread teardown
or before the controller notices that exit. The observation windows lasted
250.139–253.026 ms. All scheduling outliers remain in the CSV; none of these
times establishes a retirement bound or ordinary compiled-call cost.

Disarming clears the currently armed event without closing an active
producer's ability to arm another event. Draining this one producer before
stopping preserves its completed rearm and then removes it. Serialized flag
publication, check and rearm prevent this producer from leaving an armed
effect in either forced acquisition order. Other producers, callback
creation, registration replacement, lock dependencies and progress still
need separate reasoning under [design P4/P5 and Safety](../../../../../docs/design.md).

The absence of a second callback in a 250 ms window is a bounded observation,
not a proof that dispatch cannot arrive later. No callback handle is used
after deletion, no code or state is reclaimed while a call uses it, and no
kernel timer API, BTF migration, callback cancellation, wait restart or
compiled component is tested. This follows the
[multiple-invocation diagnostic](../posix-timer-periodic-callbacks/analysis.md)
by testing an active invocation as a producer of another effect.

## Extraction and retention

All 30 records were complete; no serial repair was needed. The extractor
requires every field, policy/index order, retained tags and final counts,
and keeps the measured armed state and second-callback counts as outcomes.
Missing records or unknown interruptions fail extraction. Raw console,
summary and commands remain unchanged. The analysis and adjacent small CSV
are committed together, and compressed raw output remains retained.
Temporary executable/initramfs files and the separate host build diagnostic
binary were removed; the existing kernel image was never copied.
