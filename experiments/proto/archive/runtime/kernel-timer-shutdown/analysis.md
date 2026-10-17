# KVM analysis: timer shutdown and callback draining are separate

Retained raw evidence is
[`results/px1-kernel-timer-shutdown-20261010a/`](../../../../../results/px1-kernel-timer-shutdown-20261010a).
`console.log.gz` contains boot, module load/unload, all 24 case records and
the final success. `commands.json` records the Kbuild and QEMU invocations;
`build.log.gz` is empty because the successful silent build emitted no
diagnostic. `compiler-qemu.txt.gz` records host tool versions; `analysis.json`
contains extracted statistics. The adjacent committed
[`measurements.csv`](measurements.csv) has 24 rows, 29 columns, 3,037 bytes,
LF line endings and nanosecond timing columns. The callback-finish offset
relative to API return is signed.

This was one actual KVM run with QEMU 8.2.2, `-enable-kvm -cpu host -smp 4
-m 512`. It read the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. The guest
identified Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC,
built October 3, 2026 with GCC 13.3.0 and GNU ld 2.42. Host GCC identifies
13.3.0. The small native C module was built through Kbuild against the
existing configured tree using `make -s -C kernel O=<existing-build>
M=<temporary-module> -j2 modules`. The module loaded and was removed
successfully; its out-of-tree module taint is visible. The guest selected
`kvm-clock`, with no clock instability, warning, Oops or kernel BUG.
This module is confined to the prototype. No kernel/product source was
changed, no kernel image was rebuilt/copied, and no BPF or whole-image
execution was attempted.

## Setup and ordering

Module initialization binds the caller to CPU 1. Each case initializes a
fresh timer, payload tag `0x12340000 + index` and completions, then starts
the timer on CPU 0 at `jiffies + 1`. Its first callback publishes entry
and remains in a bounded busy hold, because a timer softirq cannot sleep.
The callback's measured CPU was 0 in every case. A worker bound to CPU 2
releases it after a controlled 10 ms delay. The callback has a 300 ms
escape deadline; none reached it.

For synchronous APIs the caller signals the worker immediately before
entering the API, allowing it to finish. For asynchronous APIs the worker
is only signalled after the API returns, so the first callback is still
active at that return. The worker records whether the API has returned
when it releases the callback; that observation matches the intended order
in all 24 cases. The short-lived worker has an explicit task reference and
is stopped/released during cleanup.

Once released, the first callback attempts `mod_timer` with a 200 ms delay,
records pending/function state, preserves its payload tag and publishes
body completion. After the tested API has returned and that body has
completed, the caller acts as a later producer and calls `mod_timer` again
with a 200 ms delay. A second callback records the tag and does not rearm.
This is one timer with repeated arm attempts, not multiple timer objects.

| Policy | API | Active at API return | Function stored at return | Callback's arm became pending | Later arm became pending | Future callbacks |
|---|---|---:|---:|---:|---:|---:|
| 0 | `timer_delete` | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| 1 | `timer_delete_sync` | 0/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| 2 | `timer_shutdown` | 6/6 | 0/6 | 0/6 | 0/6 | 0/6 |
| 3 | `timer_shutdown_sync` | 0/6 | 0/6 | 6/6 | 0/6 | 0/6 |

All timers were not pending immediately after the tested API returned.
In the asynchronous deletion cases the callback subsequently rearmed it;
the later producer's `mod_timer` returned 1 because that event was already
pending. With synchronous deletion, the callback's rearm had been removed
before API return, but the later producer armed anew. Its `mod_timer`
returned 0, the timer became pending, and a future callback executed.

Both shutdown forms left the function field NULL after return and ignored
the later producer's arm. Its `mod_timer` also returned 0, but pending
state remained zero and no future callback appeared in the observation
window. Thus zero is not an error code for a suppressed arm. In the
non-synchronous shutdown cases that NULL field coexisted with a running
callback, which continued using its original code and payload.

The synchronous shutdown callback still observed a non-NULL function and
successfully rearmed before it finished. Shutdown then removed that event
and cleared the function before returning. This records the implementation's
actual order rather than assuming that rearm is blocked throughout the
entire synchronous wait.

## Source explanation and limits

The inspected [timer implementation](../../../../../kernel/kernel/time/timer.c)
explains these observations. `__timer_delete` performs asynchronous removal
and clears `timer->function` under the timer-base lock for shutdown, even
if the callback is running. `__try_to_del_timer_sync` returns -1 while that
timer is running; after it stops, the function detaches its pending arm and
clears the callback for shutdown. `__timer_delete_sync` retries that operation.
`__mod_timer` ignores a NULL callback and returns zero. This source account
supports the measured cases; the tests are not a proof of all interleavings.

For final cleanup every case uses `timer_shutdown_sync`, then stops/releases
the worker before reusing state or allowing module unload. Final pending,
active and function values were all zero in every case. All 36 observed
callback entries retained their tags; all 12 second callbacks had the
expected tag. Body-completion signalling alone is not treated as a full
callback return: final synchronous cleanup accounts for that remaining
execution. No code or data was reclaimed during an active callback.

Deleting synchronously drains current execution but retains Linux's timer
reuse behavior. Shutdown closes later arms; the asynchronous form still
needs current execution drained. A compiled effect inverse must preserve
the source API's semantics and account for producer closure and in-flight
calls separately under [design P4/P5 and Safety](../../../../../docs/design.md).
These operations are not interchangeable as compiler transformations.

The later producer here is the module's caller, not queued work. Shutdown
does not demonstrate that all work referring to the object is finished.
This does not exercise a timer/workqueue cycle, PREEMPT_RT, an IRQ-safe
timer, shutdown from interrupt context, locks needed by the callback,
reinitialization after shutdown, BTF migration or compiled component removal.
Absence of a future callback in the shutdown cases is bounded observation,
supported by source inspection and the final synchronous cleanup.

## Timings

Values below are minimum / median / maximum from `ktime_get_ns`; they
include API/clock costs and controlled callback release. No time is a
retirement bound or an ordinary compiled-call cost.

| API | Call duration |
|---|---|
| `timer_delete` | 0.080 / 0.100 / 0.110 us |
| `timer_delete_sync` | 13.932 / 20.859 / 34.865 ms |
| `timer_shutdown` | 0.080 / 0.090 / 0.090 us |
| `timer_shutdown_sync` | 11.450 / 25.881 / 34.779 ms |

Callback holds measured 11.309–32.106 ms despite the nominal 10 ms releaser
delay; guest scheduling and the hold's start relative to signalling affect
that interval. All outliers remain. After asynchronous returns, callback
body-finish timestamps came 11.030–22.618 ms later. Synchronous cases have
negative finish offsets, recording body completion before API return, not
negative durations. A later `mod_timer` call took 0.110–0.600 us. Future
callback observations completed in 200.433–209.135 ms after that arm;
shutdown observation windows timed out after 251.412–258.165 ms. Jiffy
rounding, timer delivery and scheduling are included.

## Extraction and retention

All 24 records were complete and no serial repair was needed. The extractor
requires every field, case/index order, retained tags, cleanup state and
terminal success; pending state, rearm returns and future callback counts
remain measured outcomes. Unknown interruptions and missing records fail
extraction. Raw console, summary and commands stay unchanged. This analysis
and adjacent small CSV are committed together, and compressed raw output is
retained. The runner removed its temporary module and initramfs artifacts.
