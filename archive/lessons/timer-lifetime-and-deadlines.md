# Timer lifetime and deadlines

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="px1-timer-deadline-state"></a>
<a id="px1-timer-deadline-state--a-recreated-timer-timeout-did-not-retain-its-original-expiry"></a>
# A recreated timer timeout did not retain its original expiry

A timer’s live state includes its outstanding deadline, not just callback type and original timeout duration. Recreating the duration from a new arm time changes the event’s expiry.

<a id="px1-timer-deadline-state--what-happened"></a>
## What happened

On 2026-10-10 [a8b6af07](https://github.com/eunomia-bpf/ebpfos/commit/a8b6af07) ran a four-vCPU native KVM hrtimer control with a 200 ms monotonic one-shot. Canceling pending work, manually moving payload fields and restarting the full relative timeout shifted expiry 51.21–52.17 ms in eight cases. Saving/rearming the absolute future expiry preserved it in eight cases. The forty-case report includes separate overdue/skip controls; all eventual callbacks and payload/default checks passed. Evidence: [the report](../../experiments/proto/archive/runtime/timer-deadline-migration/analysis.md), `results/px1-timer-deadline-20261010a/console.log.gz`. Both native bodies stayed mapped; no concurrent producer or active old callback existed.

<a id="px1-timer-deadline-state--root-cause"></a>
## Root cause

A relative timeout measures from the new arm time. The saved absolute expiry describes the already outstanding event, so duration alone is insufficient registration state.

<a id="px1-timer-deadline-state--options-and-trade-offs"></a>
## Options and trade-offs

Retaining absolute expiry preserves the future phase with small state-transfer effort. Restarting duration is simple but changes the tested Linux timing behavior. Keeping a registration live while changing its callback might avoid cancellation delay but needs additional ownership/concurrency proof and was untested. P4/P5 require faithful state/effects and compiled stock-admitted switching. Forced migration pauses dominate timings; they establish no latency bound or ordinary-call price.

<a id="px1-timer-deadline-state--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns abstract-state preservation and effect rebinding. The diagnostic uses manual migration and adds no product runtime or admission rule.

<a id="px1-timer-deadline-state--notice-it-early"></a>
## Notice it early

Compare the actual arm expiry before/after replacement, not just the configured timeout. Test future and already-passed deadlines separately.

<a id="px1-timer-deadline-state--related-lessons"></a>
## Related lessons

[px1 overdue timer notification](timer-lifetime-and-deadlines.md#px1-overdue-timer-notification), [px1 callback entry snapshot](px1-callback-entry-snapshot.md), [px1 periodic expiry count](px1-periodic-expiry-count.md).


<a id="px1-timer-disarm-unread-count"></a>
<a id="px1-timer-disarm-unread-count--restoring-a-timerfd-schedule-did-not-restore-its-unread-count"></a>
# Restoring a timerfd schedule did not restore its unread count

A timer's interval and next deadline do not describe all outstanding progress. Disarming can destroy unread expiries inside the same retained timer object, so restoring its schedule and checkpoint fields can still lose Linux-visible notifications.

<a id="px1-timer-disarm-unread-count--what-happened"></a>
## What happened

On 2026-10-10 [84564c7d](https://github.com/eunomia-bpf/ebpfos/commit/84564c7d), the native KVM [periodic-timer-rollback prototype](../../experiments/proto/archive/runtime/periodic-timer-rollback/analysis.md)
accumulated three unread expiries, queried the timer's schedule, disarmed it,
and injected failure after one, two or three candidate-field writes. Restoring
the old absolute phase and interval on the same descriptor reported two
expiries against Linux's reference total of five in all 12 negative controls.
The checked old checkpoint fields stayed intact, but pending progress did
not. Evidence: `results/px1-periodic-timer-rollback-20261010a/console.log.gz`.

<a id="px1-timer-disarm-unread-count--root-cause"></a>
## Root cause

Linux's `do_timerfd_gettime` can forward the periodic timer and account for
overruns in its internal unread count; the returned schedule does not include
that count. `timerfd_setup`, reached by `timerfd_settime` even for disarm,
clears the count. Saving interval and next deadline therefore omits state
that the disarm destroys. The timer object and its phase can survive while
its accumulated notifications do not.

<a id="px1-timer-disarm-unread-count--options-and-trade-offs"></a>
## Options and trade-offs

Restoring schedule and fields is simple and preserves phase, but loses accumulated Linux progress in this control. Retaining the old registration avoids that loss and preparation syscalls, but requires a publication policy that can leave it active. Explicitly draining and retaining the count costs a read and checkpoint coordination; it preserves progress only if transferred exactly once. This is no general instruction to drain every timer. Neither native policy establishes stock admission or a performance advantage. These alternatives address Design P4/P5 and Safety.

Retaining the original registration matched the native reference in 12
cases. Reading the unread three into the old retained count before disarm,
then rearming after failure, matched in 12 more. Each positive policy covered
all three failure positions. Reading transfers source progress and changes
the checkpoint: restoring the earlier count would lose it again. This is
timer-specific evidence for the earlier
[pending-work rollback finding](px1-rollback-pending-work.md), alongside the
[periodic expiry-count control](px1-periodic-expiry-count.md).

No candidate code or timer was published; old fields were compared at the
post-preparation checkpoint, not against a stale pre-drain count. Comparisons
used a real reference timerfd and stayed within one original period. Both
descriptors were closed after each case. The controlled 10 ms abort interval
ended before the next deadline, so this does not test expiries arriving while
disarmed, concurrent readers or timer code retirement.

<a id="px1-timer-disarm-unread-count--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns rollback, abstract-state preservation and
effect rebinding. This adds a concrete timer API trap without adding a product
runtime, verifier change or admission rule. General compiled timer migration and retirement remain open.

<a id="px1-timer-disarm-unread-count--notice-it-early"></a>
## Notice it early

Accumulate unread expiries before preparation, inject failure after each candidate write, and compare resumed totals against an unread reference. Check the checkpoint after any deliberate drain and distinguish preserving a descriptor from preserving its pending state.

<a id="px1-timer-disarm-unread-count--related-lessons"></a>
## Related lessons

[Pending-work rollback](px1-rollback-pending-work.md), [periodic expiry counts](px1-periodic-expiry-count.md), [overdue notification](timer-lifetime-and-deadlines.md#px1-overdue-timer-notification), [effect retirement](effect-ledger-retirement.md).


<a id="px1-timer-rearm-after-disarm"></a>
<a id="px1-timer-rearm-after-disarm--disarming-a-timer-left-its-running-callback-able-to-rearm"></a>
# Disarming a timer left its running callback able to rearm

Removing a timer's present expiry does not prevent an already active callback from publishing another one. A stop flag checked before a sleep also leaves a rearm interval unless its check and publication are ordered with removal.

<a id="px1-timer-rearm-after-disarm--what-happened"></a>
## What happened

On 2026-10-10 [740315bd](https://github.com/eunomia-bpf/ebpfos/commit/740315bd), the [native KVM prototype](../../experiments/proto/archive/runtime/posix-timer-rearm-stop/README.md),
[analysis](../../experiments/proto/archive/runtime/posix-timer-rearm-stop/analysis.md) and adjacent
[30-row CSV](../../experiments/proto/archive/runtime/posix-timer-rearm-stop/measurements.csv)
cite [retained compressed raw evidence](../../results/px1-posix-timer-rearm-stop-20261010a/).
Four-vCPU Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 and static glibc 2.39
ran the C++17 diagnostic. This is a user-space POSIX timer observation,
not compiled kernel execution or a product fix.

Disarming with a zero expiry reported success and zero remaining time.
Nevertheless a callback already asleep before its rearm resumed and armed
that same timer for 200 ms in all six cases. Each delivered another callback.
A stop flag also failed in all six cases when the callback had passed its
permission check before sleeping: it later observed the published stop but
still used its saved permission to rearm. Atomics avoided a language data
race without closing this authorization interval.

Draining the callback before disarming left zero remaining time and no
second callback observed in six cases. Serializing the callback's check
and rearm with the remover's flag publication and disarm did the same in
both six-case acquisition orders. In the callback-first control, the remover
was actually confirmed asleep on the callback-held mutex. Its lock wait
was 5.428–7.206 ms, including a deliberate 5 ms hold. Uncontended stop
actions took 0.900–2.320 us including clocks. These are measured costs,
not retirement bounds. All 42 observed callback invocations retained their
payload tags, completed and exited; all 30 timers were finally deleted.

<a id="px1-timer-rearm-after-disarm--root-cause"></a>
## Root cause

An effect inverse must account for active producers, not only the currently
armed effect. An empty timer state query can become obsolete when a sleeping
call resumes. A flag checked before that wait does not stop a later rearm;
the permission check and effect publication need an ordering with removal.

<a id="px1-timer-rearm-after-disarm--options-and-trade-offs"></a>
## Options and trade-offs

Draining first preserves the existing producer's behavior but retains its
state while it sleeps. Serialization closes this tested rearm path but can
make removal wait behind a sleeping mutex owner. Other producers and lock
dependencies remain separate obligations.

This extends [callback multiplicity](px1-periodic-callback-multiplicity.md)
under the existing [effect retirement obligation](effect-ledger-retirement.md).
[Design P4/P5 and Safety](../../docs/design.md) own the rule. No product implementation was changed.

Disarming is the tested stop action; final deletion occurs after the rearming
call has exited. No deleted glibc timer handle is reused. No second callback
was observed in the positive controls' 250 ms windows, which is not proof
of absence of every later dispatch. All case state stayed allocated through
process exit and executable text stayed mapped. Kernel timer shutdown,
migration, callback cancellation, restart and actual reclamation were not
tested.

Disarming alone preserves Linux timer reuse but cannot close this future producer. Serialization adds a mutex/order obligation and measured waiting; draining retains state until old execution finishes. Ignoring a legitimate old rearm without changing the contract would alter source semantics. These native diagnostics fit the design's ledger/quiescence obligations, establish no stock admission and measure no compiled switching overhead.

<a id="px1-timer-rearm-after-disarm--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety/P5](../../docs/design.md) owns effect reversal, whole-call versions and quiescence; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded execution claims. The prototype keeps native disarm, drain and serialized orders separate. A compiled runtime must preserve the source timer API and close producers under its switching protocol; no product mechanism was installed by this control.

<a id="px1-timer-rearm-after-disarm--notice-it-early"></a>
## Notice it early

Suspend a callback between permission acquisition and rearm, then remove the effect and release it. Inspect actual remaining time and delivered callbacks, not just stop return or flag visibility. Keep executable text/payload alive until every active producer has completed, and distinguish imposed waits from retirement bounds.

<a id="px1-timer-rearm-after-disarm--related-lessons"></a>
## Related lessons

[Running callbacks](timer-lifetime-and-deadlines.md#px1-posix-timer-running-callback), [callback multiplicity](px1-periodic-callback-multiplicity.md), [kernel shutdown](timer-lifetime-and-deadlines.md#px1-kernel-timer-drain-and-shutdown), [effect retirement](effect-ledger-retirement.md).


<a id="px1-timer-release-progress"></a>
<a id="px1-timer-release-progress--a-timer-dependent-release-helper-delayed-an-in-flight-timer-test"></a>
# A timer-dependent release helper delayed an in-flight timer test

A switching test’s release mechanism depended on another timer wakeup.

<a id="px1-timer-release-progress--what-happened"></a>
## What happened

On 2026-10-10 the prototype workstream recorded:

The timer-rebinding prototype held a callback until another CPU released it
after `msleep(10)`. That helper sometimes did not release before the callback's
250 ms watchdog. Raw failures and load errors remain in
`results/px1-timer-rebind-20261010b/` and `20261010c/`.

A runnable helper using a clock deadline and `cond_resched` removed the
extra timer-wakeup dependency. Nine cases then completed with callback holds
of 10.71–18.32 ms (`results/px1-timer-rebind-20261010d/console.log.gz`).
Inference: timer-wakeup dependence is a possible explanation for the failed
sleeping helper; timer migration was not traced and host scheduling remains
another possibility. One corrected run does not prove a latency bound.

The helper's task can exit before the controller's grace wait finishes, so
the prototype acquires a task reference before waking it and releases it
with `kthread_stop_put` (documented in `kernel/kernel/kthread.c`). No task
use-after-free was observed. `docs/design.md` Safety owns independent progress
of the switching machinery and lifetime of its holders.

This lessons workstream did not rerun its reported KVM experiment.

<a id="px1-timer-release-progress--root-cause"></a>
## Root cause

The recorded report infers timer-wakeup dependence as one possible explanation; host scheduling and untraced timer migration remain alternatives.

<a id="px1-timer-release-progress--options-and-trade-offs"></a>
## Options and trade-offs

Sleeping helpers are easy to implement but can depend on the subsystem whose progress the test is holding. A runnable clock-deadline helper avoids that dependency with more test scheduling work, but one completed run proves no latency bound. Holding a real task reference avoids an independent lifetime hazard; none was observed. P5 needs independent compiled handover progress, actual stock admission and faithful source contexts.

<a id="px1-timer-release-progress--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety and P4/P7](../../docs/design.md) owns the context, whole-call and independent-progress requirements; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest bounded evidence. This native diagnostic adds no product path or verifier rule.

<a id="px1-timer-release-progress--notice-it-early"></a>
## Notice it early

Identify the progress dependency of the release path and keep failed watchdog evidence.

<a id="px1-timer-release-progress--related-lessons"></a>
## Related lessons

[execution context](../../docs/dev/lessons/execution-context.md), [px1 entry gate existing sleepers](px1-entry-gate-existing-sleepers.md).


<a id="px1-posix-timer-pending-invalidation"></a>
<a id="px1-posix-timer-pending-invalidation--timer-removal-left-readiness-until-obsolete-notification-dequeue"></a>
# Timer removal left readiness until obsolete notification dequeue

Successful removal of a Linux timer registration need not immediately erase queued readiness. Deliverability, queue-held references and poll readiness are distinct states; inferring retirement or a readable event from any one of them can change source behavior.

<a id="px1-posix-timer-pending-invalidation--what-happened"></a>
## What happened

On 2026-10-10 [47979988](https://github.com/eunomia-bpf/ebpfos/commit/47979988) recorded this completed control; this workstream did not rerun it.

The [native KVM analysis](../../experiments/proto/archive/runtime/posix-timer-pending/analysis.md)
and adjacent [36-row CSV](../../experiments/proto/archive/runtime/posix-timer-pending/measurements.csv)
record [the retained raw run](../../results/px1-posix-timer-pending-20261010a/).
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 ran four vCPUs; GCC 13.3.0
compiled the C++ diagnostic. These are POSIX timer signal observations,
not compiled-component execution.

Both candidate and reference one-shot timers were confirmed pending while
their real-time signals stayed blocked. Deleting or disarming the candidate
suppressed every old notification in the measured cases. Nevertheless its
pending bit and signalfd poll readiness remained immediately after the action.
With no other event, `sigtimedwait` and nonblocking signalfd subsequently
returned `EAGAIN`, cleared readiness and delivered no record. There was no
competing consumer that could explain the empty read.

An unrelated `sigqueue` notification on the same signal survived deletion
with its own integer payload and `SI_QUEUE` origin in all six cases. A new
timer on that signal delivered its new payload with `SI_TIMER` in all six
replacement cases. All 36 untouched references delivered their original
timer payload. Final checks found no notifications; 78 timers were deleted
and all descriptors closed.

<a id="px1-posix-timer-pending-invalidation--root-cause"></a>
## Root cause

The inspected [timer source](../../kernel/kernel/time/posix-timers.c)
invalidates a queued notification's sequence at deletion or setting/disarming.
The [dequeue path](../../kernel/kernel/signal.c) later rejects that obsolete
notification, drops its queue-held reference and searches again. Meanwhile
[signalfd poll](../../kernel/fs/signalfd.c) observes pending bits. Thus
registration removal, readiness, deliverability and lifetime are different
states. Physical allocation lifetimes were not traced; the source's queued
reference explains the deferred handling without proving reclamation timing.

<a id="px1-posix-timer-pending-invalidation--options-and-trade-offs"></a>
## Options and trade-offs

Using Linux's own deletion/disarm behavior retained the observed invalidation.
Treating poll readiness as proof of an event would mishandle the empty read.
Delivering a copied old record after deletion would change this measured
behavior; flushing everything with the same signal number would also lose
independent notifications. A component effect ledger must preserve these
source semantics rather than infer completion of all effects from successful
unregistration. This does not demonstrate a generic inverse or a switching
protocol.

Retaining Linux's sequence invalidation and dequeue behavior costs more state tracking than clearing a registration flag, but preserves independent same-signal notifications and delayed stale-record removal. Eagerly draining can add work and requires coordinating all legitimate consumers; it cannot be inferred from this no-competing-consumer fixture. Copying old events or flushing by signal number changes the measured semantics. This native control supplies no stock BPF acceptance, code-size or compiled-runtime performance result.

<a id="px1-posix-timer-pending-invalidation--decision-and-rule-location"></a>
## Decision and rule location

[Design P4/P5 and Safety](../../docs/design.md) own faithful behavior and effect
retirement; no product switching rule was added. The test uses integer
payloads, not code addresses or freed pointers. No asynchronous handler,
`SIGEV_THREAD` callback, periodic timer, BTF migration, eBPF admission or
memory retirement was tested.

Delete actions and clocks took 0.630–5.200 us; signalfd stale-event reads
1.360–6.210 us. All timing outliers remain; these are not retirement bounds.
Three precisely recorded serial insertions required parsing-view repairs;
raw output is unchanged. That repeats the
[existing attribution lesson](interleaved-serial-records.md), not a new verdict.

<a id="px1-posix-timer-pending-invalidation--notice-it-early"></a>
## Notice it early

Confirm pending state before removal, inspect readiness immediately after it, then attempt dequeue with no competing consumer. Include an unrelated same-signal payload and a newly created timer, so indiscriminate flushing cannot appear correct. Track source queue-held references separately from physical reclamation, which this fixture did not trace.

<a id="px1-posix-timer-pending-invalidation--related-lessons"></a>
## Related lessons

[Effect retirement](effect-ledger-retirement.md), [periodic expiry counts](px1-periodic-expiry-count.md), [unread timer counts](timer-lifetime-and-deadlines.md#px1-timer-disarm-unread-count), [publication versus retirement](px1-rcu-publication-retirement.md), [guest output attribution](interleaved-serial-records.md).


<a id="px1-posix-timer-running-callback"></a>
<a id="px1-posix-timer-running-callback--deleting-a-posix-timer-did-not-drain-its-running-callback"></a>
# Deleting a POSIX timer did not drain its running callback

Removing a timer registration does not finish a callback that has already entered and slept. Retiring its captured payload or entry at delete return would discard state that the old invocation still uses, even if a replacement callback has completed.

<a id="px1-posix-timer-running-callback--what-happened"></a>
## What happened

On 2026-10-10 [69010580](https://github.com/eunomia-bpf/ebpfos/commit/69010580) recorded this one-shot `SIGEV_THREAD` control. Its version/tag observations describe captured diagnostic state, rather than a proved product whole-call switching protocol.

The [native KVM prototype](../../experiments/proto/archive/runtime/posix-timer-running-callback/README.md),
[analysis](../../experiments/proto/archive/runtime/posix-timer-running-callback/analysis.md)
and adjacent [32-row CSV](../../experiments/proto/archive/runtime/posix-timer-running-callback/measurements.csv)
cite the retained [compressed raw run](../../results/px1-posix-timer-running-callback-20261010a/).
Four-vCPU Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 ran a native C++17
probe linked with glibc 2.39. This is a user callback observation, not a
kernel callback or compiled eBPF component.

Each timer callback had entered and was confirmed asleep at its exact
private futex address before deletion or disarming. All 24 running old
callbacks survived that action, stayed blocked during a deliberately
imposed 5 ms hold, and resumed with their original entry version and payload
tag. All eight replacement callbacks entered, completed and exited before
the old callback was released. The old callback observed default version 2
after the switch but still ran its registered version 1 entry.

Deleting a timer with its old callback blocked took 1.520–6.630 us including
clocks. Observed old task exit came 5.289–7.011 ms later, including the
deliberate hold and replacement work. These are measured intervals, not
retirement bounds. All 40 callback invocations and 40 successful timer
deletions were accounted for. The payloads stayed live until the callbacks'
specific task IDs disappeared; publication of a body-completion flag alone
was not treated as thread exit. Internal glibc helper threads were not
included in those counts.

<a id="px1-posix-timer-running-callback--root-cause"></a>
## Root cause

Removing the registration does not establish that an already-entered call has released
the old function, payload and sleeping frame. Retiring those after the
delete return would leave the measured old invocation accessing retired
state. Waiting for entered calls preserves this behavior but allows a
sleeping callback to keep the old state alive. Rebinding the default affects
new registrations without changing the captured old invocation. Restarting
or cancelling the old call needs separate Linux behavior reasoning; neither
was tested here.

<a id="px1-posix-timer-running-callback--options-and-trade-offs"></a>
## Options and trade-offs

Deleting or disarming first leaves these entered invocations needing their captured state. Waiting for their actual exit preserves this source behavior at the cost of retaining old state through a sleep. Publishing a new default can serve new registrations while the old captured version/tag remains; that coexistence in one diagnostic binary is no proof of compiled replacement. Cancellation or restart would need the original Linux thread/effect behavior preserved and was not tested. Immediate reclamation contradicts the measured old access. [Design P4/P5 and Safety](../../docs/design.md) requires quiescence/restart and effect retirement; the native test establishes no stock admission or compiled-runtime performance, and imposed holds cannot bound retirement.

<a id="px1-posix-timer-running-callback--decision-and-rule-location"></a>
## Decision and rule location

This is distinct from [obsolete pending timer signals](timer-lifetime-and-deadlines.md#px1-posix-timer-pending-invalidation),
which were suppressed on dequeue. It is a concrete native example of the
existing [effect retirement obligation](effect-ledger-retirement.md), not a
new product mechanism or a proposed native route. [Design P4/P5 and Safety](../../docs/design.md)
own the rule. No executable text or payload was reclaimed, no periodic timer
was used, and no BTF migration or whole-call proof was attempted.

<a id="px1-posix-timer-running-callback--notice-it-early"></a>
## Notice it early

Confirm that the old callback entered and sleeps at its exact private futex before removal. Distinguish timer-delete return, last payload access, body-completion flag and actual task exit. Include a replacement that finishes while the old invocation remains blocked; these phases expose a lifetime gap that a registration count alone misses.

<a id="px1-posix-timer-running-callback--related-lessons"></a>
## Related lessons

[Periodic invocation multiplicity](px1-periodic-callback-multiplicity.md), [pending timer invalidation](timer-lifetime-and-deadlines.md#px1-posix-timer-pending-invalidation), [effect retirement](effect-ledger-retirement.md), [existing sleeping entries](px1-entry-gate-existing-sleepers.md), [restart effects](px1-entry-restart-partial-effects.md).


<a id="px1-kernel-timer-drain-and-shutdown"></a>
<a id="px1-kernel-timer-drain-and-shutdown--kernel-timer-deletion-drained-a-callback-but-left-rearm-valid"></a>
# Kernel timer deletion drained a callback but left rearm valid

Draining current execution and disabling future timer arms are separate Linux operations. A removal that waits for an old callback may still allow later reuse, while an asynchronous shutdown can close reuse with old code still running.

<a id="px1-kernel-timer-drain-and-shutdown--what-happened"></a>
## What happened

On 2026-10-10 [e997c38e](https://github.com/eunomia-bpf/ebpfos/commit/e997c38e), the [native KVM prototype](../../experiments/proto/archive/runtime/kernel-timer-shutdown/README.md),
[analysis](../../experiments/proto/archive/runtime/kernel-timer-shutdown/analysis.md) and adjacent
[24-row CSV](../../experiments/proto/archive/runtime/kernel-timer-shutdown/measurements.csv)
cite [retained compressed raw output](../../results/px1-kernel-timer-shutdown-20261010a/).
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 ran the native diagnostic module
on four vCPUs. There is no eBPF admission or execution claim.

With a callback held on CPU 0, both synchronous removal operations returned
after it finished. `timer_delete_sync` removed the callback's rearm but
permitted a later producer to arm again; six later callbacks executed.
`timer_shutdown_sync` removed that rearm, cleared the stored function and
ignored all six later arm attempts. In these synchronous shutdown cases,
the callback itself still rearmed while running, before shutdown finished.

Non-synchronous shutdown also suppressed later arms, but its NULL function
field coexisted with an active old callback in all six cases. That callback
continued with its original code and payload. Closing the callback field
therefore did not establish quiescence. Non-synchronous deletion neither
drained the callback nor prevented its later rearm. All 24 cases and 36
observed callback entries completed with retained payload tags; final
synchronous shutdown and worker cleanup left no pending/active timer or
stored function reference.

The inspected [Linux implementation](../../kernel/kernel/time/timer.c)
clears the function under the timer-base lock for asynchronous shutdown.
Synchronous removal retries while the callback runs and detaches/clears
after it finishes. A NULL function makes `mod_timer` ignore the arm and
return zero. The same zero return accompanied a successful new arm after
synchronous deletion, so return value alone did not establish rearm outcome.

<a id="px1-kernel-timer-drain-and-shutdown--root-cause"></a>
## Root cause

Draining current execution and closing future producers are separate
retirement obligations. Synchronous deletion preserves timer reuse;
shutdown closes that reuse, with its asynchronous variant leaving old
execution alive. The compiler must preserve the source operation's meaning;
using a stronger shutdown for every deletion changes reuse behavior.
An effect ledger must also account for producer work that still owns code
or payload even if its timer arm will be ignored.

<a id="px1-kernel-timer-drain-and-shutdown--options-and-trade-offs"></a>
## Options and trade-offs

Deletion preserves reuse but requires retirement to close other producers separately. Shutdown closes this timer's future arms, and its synchronous form also drains present execution; substituting it for ordinary deletion changes Linux behavior. Asynchronous shutdown has low observed call cost but cannot authorize immediate reclamation. Synchronous draining adds waiting and lock/dependency obligations. These options fit [Design P4/P5](../../docs/design.md) only with the source operation and whole-call protocol preserved; the module supplies no stock-verifier or compiled performance result.

Synchronous calls took 11.450–34.865 ms, including a controlled 10 ms
release and guest scheduling; asynchronous calls took 0.080–0.110 us
including clocks. These are not retirement bounds. The later producer here
was a direct caller, not queued work. PREEMPT_RT, lock cycles, timer/workqueue
cycles, BTF migration and actual code reclamation were not tested.

This adds kernel API evidence to the [POSIX timer rearm lesson](timer-lifetime-and-deadlines.md#px1-timer-rearm-after-disarm)
under [effect retirement](effect-ledger-retirement.md) and
[design P4/P5 and Safety](../../docs/design.md). No product implementation
was changed. Code and state remained valid until final synchronous cleanup.

<a id="px1-kernel-timer-drain-and-shutdown--decision-and-rule-location"></a>
## Decision and rule location

[Linux timer.c](../../kernel/kernel/time/timer.c) owns the distinct deletion/shutdown APIs. [Design Safety/P5](../../docs/design.md) owns producer closure and code retirement; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest native/compiled scope. The effect ledger must retain the source inverse's meaning and account for other active producers.

<a id="px1-kernel-timer-drain-and-shutdown--notice-it-early"></a>
## Notice it early

Test a later arm after synchronous removal and an active old callback after asynchronous shutdown. Observe pending state, stored function and actual execution as well as return values. A NULL callback field or return zero alone proves neither quiescence nor the arm's outcome.

<a id="px1-kernel-timer-drain-and-shutdown--related-lessons"></a>
## Related lessons

[POSIX timer rearm](timer-lifetime-and-deadlines.md#px1-timer-rearm-after-disarm), [running callbacks](timer-lifetime-and-deadlines.md#px1-posix-timer-running-callback), [work-request ownership](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request), [effect retirement](effect-ledger-retirement.md).


<a id="px1-overdue-timer-notification"></a>
<a id="px1-overdue-timer-notification--a-passed-deadline-was-still-an-outstanding-notification"></a>
# A passed deadline was still an outstanding notification

An expiry that passed during replacement does not imply its pending notification can be discarded. Preserved fields and an inactive replacement can still leave work permanently undelivered.

<a id="px1-overdue-timer-notification--what-happened"></a>
## What happened

On 2026-10-10 [a8b6af07](https://github.com/eunomia-bpf/ebpfos/commit/a8b6af07) forced a one-shot timer migration across its saved expiry. Rearming that past absolute deadline delivered one new callback 24.75–48.68 μs later in eight native KVM cases. Eight deliberate skip controls left no active timer and no callback through 20.85–21.02 ms observation; explicit repair arms delivered each event once. Evidence: [the report](../../experiments/proto/archive/runtime/timer-deadline-migration/analysis.md), `results/px1-timer-deadline-20261010a/console.log.gz`. Manual payload/default transfer passed; old code stayed mapped, old callbacks were inactive and writes were not an eBPF migration test.

<a id="px1-overdue-timer-notification--root-cause"></a>
## Root cause

Canceling removed the original delivery mechanism. A saved deadline is state, not a scheduler; skipping rearm because no duration remained failed to restore the outstanding event.

<a id="px1-overdue-timer-notification--options-and-trade-offs"></a>
## Options and trade-offs

Rearming the saved past expiry recovered this one-shot notification at scheduling cost, necessarily late after the forced pause. Discarding it would be valid only for source behavior that actually discards overdue work. Avoiding the delivery gap requires a different tested protocol; no long pause can deliver on time while its sole timer is absent. P4/P5 require source-specific delivery state, not universal replay. Stock verification is unchanged; observed recovery is not a general liveness/latency proof.

<a id="px1-overdue-timer-notification--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns effect rebinding and preserved abstract state. The native control supplies a negative example, not a product timeout policy.

<a id="px1-overdue-timer-notification--notice-it-early"></a>
## Notice it early

After migration, inspect active registration and callback count together with saved expiry. Include a no-rearm control and verify repair delivery without claiming timely delivery.

<a id="px1-overdue-timer-notification--related-lessons"></a>
## Related lessons

[px1 timer deadline state](timer-lifetime-and-deadlines.md#px1-timer-deadline-state), [px1 work reopen empty check](px1-work-reopen-empty-check.md), [px1 periodic expiry count](px1-periodic-expiry-count.md).


<!-- End of merged records. -->
