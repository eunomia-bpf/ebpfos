# Posix timer running callback — retained report

Commands retain their original repository working-directory context.

## Original report

# KVM observations: running callbacks survive timer removal

The retained raw directory is
[`results/px1-posix-timer-running-callback-20261010a/`](../../results/px1-posix-timer-running-callback-20261010a).
Its `console.log.gz` contains the actual boot, 32 case records and successful
terminal counts; `build.log.gz` and `commands.json` record compilation and
the invocation. `compiler-qemu-libc.txt.gz` records host tool versions;
`analysis.json` contains extracted statistics. The adjacent committed
[`measurements.csv`](../../experiments/proto/archive/runtime/posix-timer-running-callback/measurements.csv) contains all 32 cases, 30 columns,
3,783 bytes, with timings in nanoseconds and flags/counts as integers.

This was one real KVM run using the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. QEMU 8.2.2
used `-enable-kvm -cpu host -smp 4 -m 512`. The guest identified Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3,
2026 with GCC 13.3.0 and GNU ld 2.42. The probe was compiled with host
G++ 13.3.0, `-std=c++17 -O2 -g -static -pthread -Wall -Wextra -Werror`.
The linked runtime reported glibc 2.39; the host package was
`2.39-0ubuntu8.6`. The guest selected `kvm-clock`; no clock instability,
warning, Oops or kernel BUG appeared. No kernel change or full-image batch
was run. This is native Linux/glibc evidence, not stock BPF admission.

## Method and counts

Each case creates a one-shot `CLOCK_MONOTONIC` timer with a relative 1 ms
expiry. The timer specifies an old callback entry and a pointer to its
payload. The callback saves its version, payload tag and current default,
publishes its TID, then sleeps on a private futex gate. Before the action,
the controller checks both task state `S` and `/proc/self/task/<tid>/syscall`:
`SYS_futex`, the exact gate address, and `FUTEX_WAIT_PRIVATE`. Entry
acknowledgement alone is insufficient to establish that the callback sleeps.

| CSV policy | Action | Cases | Callback already done at action return | Old still blocked after action and later hold |
|---|---|---:|---:|---:|
| 0 | Release callback, observe its task exit, then delete timer | 8 | 8 | 0 |
| 1 | Delete while old callback sleeps | 8 | 0 | 8 |
| 2 | Disarm while old callback sleeps; delete after its exit | 8 | 0 | 8 |
| 3 | Delete while old sleeps, publish default 2, create replacement | 8 | 0 | 8 |

For policies 1–3 the controller leaves the old gate closed, sleeps for
5 ms, then verifies that the callback is still in its own futex wait before
releasing it. Policy 3 first starts a new callback on a distinct payload,
confirms both callbacks blocked at once, deletes the replacement timer,
then releases and observes the new callback's task exit while the old gate
remains closed. Those checks succeeded in all eight replacement cases.

Every old callback recorded function version 1 both before and after its
wait, and its tag `0x12340000 + index` was retained. All new callbacks
recorded version 2 and tag `0x23450000 + index` before and after their wait.
In policy 3 the old callback's observed current default changed from 1 to
2, while its registered entry and payload stayed old. This demonstrates
captured callback binding, not a general proof of whole-call versioning:
the two entry functions intentionally share diagnostic code.

The callback publishes `done` at its final payload access. The controller
also waits until that specific TID disappears from `/proc/self/task` before
letting either stack-allocated payload go out of scope. Thus callback-body
completion and task exit are observed separately. All 40 callbacks entered
once, completed and had their task exit observed. All 40 created timers were
successfully deleted. glibc's internal helper threads are outside those
counts; the test does not claim their removal or global thread quiescence.

## Timing

All measurements use `CLOCK_MONOTONIC`. Action costs include the library
operation and surrounding clocks; the held interval also includes procfs
checks and scheduling. Values below are minimum / median / maximum.

| Policy | Action (us) | Action return to old task exit observed (ms) |
|---|---|---|
| 0: delete after exit | 1.750 / 2.005 / 5.500 | Not timed |
| 1: delete while blocked | 1.770 / 2.765 / 6.630 | 5.289 / 5.332 / 5.523 |
| 2: disarm while blocked | 0.810 / 1.005 / 1.110 | 5.284 / 5.310 / 5.390 |
| 3: delete and replace | 1.520 / 1.780 / 5.780 | 6.673 / 6.740 / 7.011 |

Policies 1/2 checked the old callback still blocked 5.113–5.284 ms after
the action. Policy 3 checked it after 6.498–6.837 ms, including creation,
execution and exit of the new callback before the deliberate 5 ms hold.
Replacement create/arm took 2.010 / 2.280 / 5.660 us; the new callback task
exit was observed 1.385 / 1.445 / 1.725 ms after the old deletion returned.
Across policies 1–3, release to the callback's final timestamp took
33.190–102.400 us; release to task exit observed took 168.970–257.100 us.
These include scheduling and polling costs and are not lifetime bounds.
The 5 ms hold was imposed by this test, not a minimum required by Linux.
All recorded outliers remain in the CSV.

## What the result establishes and its limits

Successful deletion or disarming did not release a callback already running
in these cases. The callback subsequently executed its original entry and
accessed its original payload. Therefore an inverse that only deletes the
timer cannot establish that the old function and payload have no active
users. A replacement callback can finish while the old callback still
needs both. This extends the earlier
[pending signal test](../../experiments/proto/archive/runtime/posix-timer-pending/analysis.md): invalidating a
pending notification and draining an entered invocation are separate cases.

As source context, the old implementation displayed in the glibc developer's
[April 2025 change proposal](https://sourceware.org/pipermail/libc-alpha/2025-April/165800.html)
copies the callback function and signal value into per-invocation state;
deletion removes the registration descriptor. This is a possible explanation
for the measured separation, not identification of this Ubuntu package's
exact implementation or a claim that the proposed rewrite was installed.
The KVM records establish the behavior tested here independently.

This uses glibc user-space `SIGEV_THREAD` callbacks, not a kernel timer
callback or compiled component. All executable text stays mapped and
payloads stay valid; no use-after-free, code unmapping, BTF migration,
restart-at-entry, periodic overlap or callback cancellation is attempted.
The imposed gate does not itself determine a Linux-compatible restart point.
Actual runtime retirement still needs the P4/P5 lifetime and wait reasoning
in [design.md](../../docs/design.md).

## Serial extraction

One inspected kernel message interrupted record 0 between `index` and `=0`:

```text
[    1.266712] probe (73) used greatest stack depth: 13568 bytes left
```

The exact bytes end in `\r\n`. The extractor removes this one exact string
only from its parsing view, then requires all fields of all 32 records and
the terminal counts. Unknown interruptions remain errors. Neither compressed
raw output nor the runner's summary is edited; the summary consequently
contains the split fragment, and `console.log.gz` is the source for CSV
extraction. This is the already-known
[serial attribution issue](../lessons/interleaved-serial-records.md).
CSV line endings are LF. Both analysis and extract are committed together;
the compressed raw directory remains retained.
