# Posix timer periodic callbacks — retained report

Commands retain their original repository working-directory context.

## Original report

# KVM analysis: a periodic timer has multiple active invocations

Raw evidence is retained under
[`results/px1-posix-timer-periodic-callbacks-20261010a/`](../../results/px1-posix-timer-periodic-callbacks-20261010a).
`console.log.gz` records boot and all observations; `build.log.gz` and
`commands.json` record compilation and the KVM invocation.
`compiler-qemu-libc.txt.gz` contains host tool versions, and `analysis.json`
contains extracted statistics. Adjacent committed extracts are
[`measurements.csv`](../../experiments/proto/archive/runtime/posix-timer-periodic-callbacks/measurements.csv), 24 cases / 20 columns / 1,852 bytes,
and [`callbacks.csv`](../../experiments/proto/archive/runtime/posix-timer-periodic-callbacks/callbacks.csv), 60 invocations / 13 columns / 3,998
bytes. Counts and flags are integers; all time columns are nanoseconds.
The callback entry offset is signed because each measured entry preceded
the action return. Both CSV files use LF line endings.

One actual KVM run used QEMU 8.2.2 with `-enable-kvm -cpu host -smp 4
-m 512`. It read the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. The guest
identified Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC,
built October 3, 2026 with GCC 13.3.0 and GNU ld 2.42. Host G++ 13.3.0
compiled the native C++17 probe with `-O2 -g -static -pthread -Wall
-Wextra -Werror`. The linked runtime reported glibc 2.39; the host package
was `2.39-0ubuntu8.6`. The guest selected `kvm-clock`; no clock instability,
warning, Oops or kernel BUG appeared. This is a native process diagnostic,
not a kernel rebuild, eBPF execution or whole-image batch.

## Setup and observations

Each case has one timer, an immutable payload tag `0x12340000 + index`,
and retained per-invocation records. A callback reserves a distinct record,
saves its TID, version marker 1 and payload tag, then publishes readiness
and waits on its case's futex. The controller checks task state `S` plus
`SYS_futex`, `FUTEX_WAIT_PRIVATE` and the exact wait-word address through
`/proc/self/task/<tid>/syscall`. A readiness flag alone is not treated as
proof that the thread has reached its wait.

The `CLOCK_MONOTONIC` timer has a relative first expiry of 1 ms. Policies
1–3 additionally have a 10 ms interval. The controller waits for at least
three entered, sleeping callbacks before changing a periodic timer. This
is a chosen observation point, not a limit of three callbacks per timer.
The probe records any additional entered invocations up to 64 per case;
there were none in this run. Capacity is a diagnostic bound, not a product
restriction or a general statement about glibc.

| CSV policy | Stop action and drain | Cases | Invocations per case | Blocked after action and 5 ms hold | Still blocked after first callback exit |
|---|---|---:|---:|---:|---:|
| 0 | Delete one-shot timer; release its callback | 6 | 1 | 1 | Not staged |
| 1 | Delete periodic timer; release all callbacks | 6 | 3 | 3 | Not staged |
| 2 | Disarm periodic timer; release all, then delete | 6 | 3 | 3 | Not staged |
| 3 | Delete periodic timer; release one, then the rest | 6 | 3 | 3 | 2 |

In every policy the callback gates stay closed for a deliberate 5 ms
after the action. All recorded invocations were still asleep at the hold
check. In policy 3 the controller releases only slot 0, observes that
specific thread's exit, sleeps for another 5 ms, and confirms the remaining
two still blocked; only then does it release them. Its completion count
was one at that intermediate check. The wake operation advances a sequence
word before waking sleepers, so a thread approaching the futex cannot lose
a release between its condition check and sleep. This is native test
coordination, not a component retirement implementation.

The 60 callback records show version marker 1 and the original case tag
both before and after each wait. All held callbacks had distinct TIDs
within each case. The `done` flag is published at the last invocation-state
access; the controller separately observes each callback's task disappear
from `/proc/self/task`. Every observed invocation completed and had its
thread exit observed. All 24 created timers were successfully deleted,
including the six disarmed timers removed after draining their calls.

The final collection follows an additional 50 ms observation window after
the last case. No recorded callback entered after its timer's stop action
returned: `entered_after_action` is zero in both extracts. This bounded
observation does not establish absence of all possible later dispatch.
Case and invocation storage is static and remains allocated until process
exit, and all executable text remains mapped. The test never frees storage
on the basis of a quiet window. Internal glibc helper threads are outside
the invocation counts and are not claimed to have been retired.

## Timings

Times use `CLOCK_MONOTONIC`; minimum / median / maximum follow. Action cost
includes the glibc operation and surrounding clocks. Exit timing includes
the imposed waits, procfs checks, wakeups, scheduling and polling.

| Policy | Stop action (us) | Action return to last task exit observed (ms) | Release-all to last task exit observed (us) |
|---|---|---|---|
| 0: one-shot delete | 1.820 / 1.980 / 4.750 | 5.310 / 5.321 / 6.648 | 175.230 / 176.100 / 1511.940 |
| 1: periodic delete | 2.020 / 2.220 / 10.630 | 5.422 / 5.532 / 5.648 | 203.410 / 237.015 / 431.510 |
| 2: periodic disarm | 1.470 / 1.975 / 4.100 | 5.426 / 5.530 / 5.747 | 205.070 / 271.735 / 410.420 |
| 3: delete, release one first | 2.290 / 2.775 / 5.990 | 10.739 / 10.833 / 11.051 | 197.640 / 199.335 / 421.240 |

Periodic hold checks occurred 5.207–5.532 ms after action return. Releasing
the first callback in policy 3 took 102.210 / 236.440 / 295.030 us until
its task exit was observed. Initial create/arm ranged 2.250–350.640 us
across all cases; the first one-shot setup took 350.640 us. The experiment
does not isolate one-time work or attribute that outlier to a particular
library operation. All outliers remain in the CSV,
including the one-shot 1.512 ms exit-observation delay. No timing is a
retirement bound or an ordinary compiled-call cost.

## What it teaches and scope

One registration can produce multiple calls whose lifetimes overlap.
The successful inverse of that registration does not finish any of those
already-entered calls. Finishing one callback leaves the other invocations
with the same old payload and executable entry. An effect ledger's count
of registered timers therefore cannot substitute for accounting for all
active users of old code and data. This adds multiplicity to the earlier
[one-shot lifetime observation](../../experiments/proto/archive/runtime/posix-timer-running-callback/analysis.md).
Waiting for all entered calls preserves the observed behavior but still
allows sleeping calls to delay retirement. Forcing a restart or cancellation
needs separate Linux behavior reasoning under
[design P4/P5 and Safety](../../docs/design.md).

The native callback retains one shared case payload; it is not compiled
kernel code and does not change layout or implementation while running.
This does not count all timer expiries, establish signal-overrun behavior,
prove future dispatch impossible, test callback rearming, retire code, or
provide a generic quiescence algorithm. All effects and calls studied here
belong to this small native process.

## Extraction and retention

No serial record was split and no parsing repair was needed. The extractor
requires every field, all 24 indices, every invocation slot, the per-case
counts and the terminal totals. It rejects missing records and unknown
serial interruptions instead of omitting cases. Raw console, summary and
commands remain unchanged. The analysis and both small extracts are
committed together; compressed raw output is retained. Temporary executable
and initramfs files were removed by the runner; the separate host build
diagnostic left no binary behind.
