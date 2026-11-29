# Scoped sleeper expiry

Question: can a scoped timer-start version reduce delayed control-loop
completion without changing ROS2 commands, timing definitions or the image?
The 2026-11-29 11:05 coordinator assignment authorizes one scoped cohort
using the original1640 set after a host dry run.

Selection and expected effect: when a user sleeper's deadline is already
past, complete it synchronously instead of programming a minimum-delay
clock event and waiting for interrupt/wakeup/scheduling. The expected effect
is shorter recovery from a late absolute sleep and fewer unnecessary timer
interrupts. The primary expectation concerns observed completion intervals;
controller read/update/write execution p99 excludes sleep, so an improvement
in that value, observed execution-over-period count or pgbench TPS is not
assumed. Outcomes are recorded even if they worsen.

The implementation adapts Thomas Gleixner's
[expired-user-timer work](https://lore-kernel.gnuweeb.org/lkml/20260408114952.604232981@kernel.org/T/)
(bd5956166d20 and b40c927345a9). It uses the frozen boolean start interface's
ordinary reprogram request; active-timer forced reprogram and deferred/remote
cases retain their existing behavior. A comparison under the existing timer
base lock makes the expiry scheduling decision before device programming.
The existing sleeper task state then avoids schedule. There is no added
diagnostic, admission predicate, tracepoint, busy wait or new clock source.

Alternatives considered: PREEMPT_RT's
[hard-expiry sleeper policy](https://docs.kernel.org/core-api/real-time/differences.html)
does not improve this non-RT image's already-hard ordinary sleeper delivery.
Threaded IRQs/priority-inheritance locks require changes to the frozen image.
[Remote wake-list bypass](https://lkml.iu.edu/2109.3/04428.html) targets
RT wakeup delay, but interrupt-origin wakeups do not reliably execute in the
sleeping loop's selected mm. It is not selected for this scoped experiment.
[The ECRTS2020 latency analysis](https://retis.santannapisa.it/~tommaso/publications/ECRTS-2020.pdf)
also motivates retaining IRQ and host delays separately from scheduler cost.

Frozen hostability: kernel c6426300d832 has HIGH_RES_TIMERS, SMP and
PREEMPT_LAZY, without PREEMPT_RT/NO_HZ. Actual Native machine code has
common_nsleep tail-call hrtimer_nanosleep; that function and its restart
call do_nanosleep, which inlines the old sleeper-start code. Therefore the
one component publishes hrtimer_nanosleep and do_nanosleep and carries the
proposed sleeper helper in their compiled closure. Existing timer structs,
locks, native helpers and callback remain. No image, kernel, Native,
compiler, verifier or JIT rebuild is part of the experiment. The global
ten-root publication repair is reused unchanged through each guest's lifetime.

The existing producer replaces those two entries in the retained1026-entry
code-generation control package and reuses every other entry. Its new
base-package option feeds the same package generator; no second producer or
whole-image Source build is introduced. The single persistent output for
this component is raw/case3-sleeper-expiry in the shared tree. The previous
control is an existing input and retained evidence, not another new build.

Setup: original1640 forty-arm alternating Native/AOT and workloads/process
scopes, period1000us, four vCPUs/4096MiB, same commands and normal host
contention. ROS2 uses the unchanged10s pgbench/15s stress commands and the
existing signalled statistics window; the generic60s cyclic duration is
not relabelled as a ROS2 duration. One cohort, no quiet-host timing, tuning,
new publication gate or arm replay. Verifier/site results stay diagnostic;
the proposed component is published in the trusted tier. Host prepare and
the actual generated shell parse precede the guest job.

| Observation | Result |
|---|---|
| Producer / emitted closure | pending |
| Scoped cohort / publication | pending |
| Execution >1000us / observed samples | pending |
| Execution p99; completion p99/max | pending |
| pgbench TPS | pending |

Limits: no measured gain yet. A synchronous-expiry decision does not change
CPU priority, period or affinity and cannot eliminate unrelated interrupts,
host scheduling, statistics loss or slow application callbacks. The missing
and nonzero-status arms remain beside results, including the control
cohort's findings and position observations. No complete-kernel RT bound is
inferred from the component. Results will be reported beside1725 and2009,
with33940da22a's code-generation control kept separately.
