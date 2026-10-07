# Wait handover: predicates, wakeups and operation progress

This refines the wait/restart obligation in [component-switching.md](component-switching.md)
for the end state. It is a conditional design argument with source observations
and symbolic diagnostics, **not an implemented lowering, stock-admitted wait
closure, Linux memory-model proof, liveness theorem or KVM switching proof**.
The complete subsystem and compiled switching dependencies remain missing.

## Source behavior that must survive

Review uses the minimal cohort's kernel commit
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, with complete source files archived
under `results/m2-wait-handover-20261007.tar.gz`. The current kernel checkout
can have a different revision; these observations use the pinned source.

- `___wait_event` in `include/linux/wait.h` prepares the wait **before** testing
  its predicate, checks interruption, sleeps, and checks again. The interruption
  return is not an unconditional wait registration.
- `prepare_to_wait_event` in `kernel/sched/wait.c` updates the queue and task
  state under the queue lock. The signal path removes the entry; the caller
  still checks the predicate before returning the interruption result.
- `default_wake_function` invokes `try_to_wake_up`. The scheduler changes a
  matching task state toward runnable, serialized against other wakes and
  scheduling. A wake is not an increment of an operation count.
- `autoremove_wake_function` unlinks only after a successful wake result.
  `finish_wait` restores runnable state and removes a still-linked entry.
  Keeping a registration address without those task/list semantics is insufficient.
- `__wake_up_common` passes mode/key/flags to callbacks and observes their
  return value. Successful exclusive callbacks affect the wake quota and
  which waiter is selected. Replaying these callbacks after publication can
  change selection even if no input byte is duplicated.
- `wait_woken`/`woken_wake_function` use a separate woken flag and paired
  barriers; their protocol is not interchangeable with the default wait form.

These are properties of the source, not evidence that its synchronization or
scheduler dependencies already compile. [WAIT-HANDOVER.md](../../experiments/m2-busybox-set/WAIT-HANDOVER.md)
measures all ten reviewed roots on the original read-only LLVM census. Every
row is open. In particular, `__wake_up_common` has one known direct body and
an unresolved callback; one direct name is not a complete leaf closure.

## Notifications and conserved work have different meanings

An accepted pipe byte, request, timer firing or other source occurrence keeps
its source disposition and progress. The switching proof must preserve those
occurrences and their outputs according to the source contract. A wakeup
merely enables a task to recheck its condition: duplicate or spurious wakes
can coalesce without creating additional work. A resumed task can find the
predicate false because another task consumed the resource.

Consequently the protocol must not turn each wake into one invocation of the
subsystem operation, or require one emitted output for each wake. The older
finite event model has one abstract wake notification in its scenario; its
once-delivery accounting does not establish that arbitrary Linux wakes have
once-per-wake operation semantics. Its operation/progress outputs remain
separate from that readiness hint.

For a single non-exclusive default waiter with matching wake mode, a Boolean
pending-runnable obligation is a useful specification abstraction. Repeated
notifications combine by OR. This Boolean is **ghost readiness state**, not a
proposed new flag in every kernel call or a replacement wait implementation.
Actual task flags, source list state and barriers still have to be compiled
faithfully. Arbitrary callback keys, exclusive quotas, signals, timeout
arithmetic and `wait_woken` flags require their own source-state abstraction.
They cannot be reduced to this Boolean.

## Registration, recheck and the lost-wakeup window

Let `A` arm the wait and publish its source sleep state; `R` recheck a stable
predicate; `D` publish the condition; `W` perform the compatible wake; and
`S` attempt to sleep. Assume distinct linearization positions, `A < R < S`
and `D < W`. The source predicate remains true after `D` for this local
argument. Wake dispatch reaches the same live registration and its task
state, with the required memory ordering.

If the predicate is false at `R`, then `R < D`, so `A < D < W`. A wake that
completes before `S` therefore observes the armed waiter and leaves it
runnable; it cannot be lost before registration. If `W < A`, then
`D < W < A < R`, so the predicate succeeds at recheck and the waiter does not
need that wake to proceed. A wake that happens after `S` follows the ordinary
sleep/wake path. This is an ordering case split, not a guarantee that a
future wake or scheduler execution occurs.

Rechecking before arming admits the counterexample
`R < D < W < A < S`: the waiter sees false, misses the notification and then
sleeps despite a persistent true predicate. Waking before publishing the
condition admits another. Compiled lowering and handover must preserve the
source ordering, rather than repairing it with a runtime check for admission.
The sequential positions assume the required source lock/barrier protocol;
they do not prove it under LKMM, interrupt/NMI entry or weak memory.
A transient predicate or another consumer invalidates the persistent-predicate
premise; a false recheck is then normal and needs the full source loop.

## During the closed switching epoch

The update still closes affected entries and drains old frames before
changing code or layouts. A waiter is transferable only after its entire
continuation, partial operation progress, registration, task state, predicate
state and remaining source obligations are represented. The caller-frame and
operand censuses do not establish this representation or its lifetime.

A compatible notification racing preparation must have one source-linearized
place to take effect. Any temporary parking storage must be stable, synchronized
and independent of the code/layout being changed, or join a separately proven
handover. It is active only for the update; ordinary calls keep direct bindings
and pay no switch counter or lookup cost. This document adds no runtime.

For the scoped Boolean abstraction, if the migration checkpoint contains
readiness `b` and a compatible notification accepted afterward contributes
`n`, the released readiness is `b OR n`. The OR composition is idempotent and
retains both obligations. It requires a final synchronized observation of all
notifications through the handover cut; computing OR from two stale snapshots
is not sufficient. Commit and abort preserve the current notification state,
not just the migration checkpoint. Restoring `b=false` after `n=true` loses
readiness. Source work and its completed progress likewise stay at their current
frontier, as argued in [switching-preservation.md](switching-preservation.md).

An enabled continuation has one execution owner. Two notifications may both
request it, but they cannot both claim the same parked operation concurrently.
A source-linearized claim makes the first owner's state visible before the
second attempts to claim it. Reading the same inactive snapshot in two CPUs
admits two owners. This is an implementation obligation for compiled
synchronization, not permission to invent a trusted multi-instruction atomic
operation. The Boolean model proves no physical lifetime or memory ordering.

Rebind the wait callback/restart locations under the closed epoch, preserve
source notification/selection state and release the consistent type/version
graph. A transferred autoremove entry can already be unlinked; reconstructing
it as newly registered can change selection. Unrepresentable exclusive/signal/
timeout/callback state must drain in its original source protocol before an
update. Supporting these source forms is necessary before declaring pipes
switchable; the simple non-exclusive argument does not admit the pipe closure.

## Conditional diagnostics and remaining experiment

[check-wait-handover-lemmas.py](../../experiments/m2-busybox-set/check-wait-handover-lemmas.py)
uses Z3 5.1.0.0: **10 UNSAT pointwise formulas and four SAT omitted-premise
controls**. It checks the ordering case split, retention/idempotence/commutation
of readiness, preservation of a notification after the checkpoint, serialized
resume ownership and isolation of another record's readiness. Controls expose
recheck-before-arm, wake-before-condition, stale readiness restoration and
concurrent claims from one snapshot. Formulas and countermodels are archived.

An induction over arbitrarily many compatible notifications gives OR of the
initial readiness and those notifications: the base is the initial bit; each
notification adds its bit by OR, preserving existing readiness. That written
induction assumes source-linearized recording and the restricted abstraction.
The script proves the pointwise algebra, not a complete wait transition system,
source-code refinement, scheduler progress or the Cordis extension.

The real four-vCPU closure experiment must include blocked readers/writers,
partial progress, repeated/spurious wakes, a wake at each supported migration/
publication/abort boundary, and forward/back layout migration. Compare input
and output disposition and actual values with native Linux run separately;
compare exclusive selection, error/timeout results and registration retirement
where the source makes them observable. Do not count wake multiplicity as
operation multiplicity. This experiment remains unexecuted: the complete
subsystem and compiled synchronization, scheduler, restart/migration,
object/reference discovery, publication and independent handover closures
are not yet admitted. Headline coverage gains **zero** from this argument.
