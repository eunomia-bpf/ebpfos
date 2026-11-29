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
| Producer / emitted closure | 2643 completes0; two text roots with proposed sleeper helper |
| Host preparation | original40 plans match; four previews/14shells parse0 |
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

2643/trial1795952464380528905 on de59e3866b completes11:41:19UTC,
return0/14.603s,peakPSS876,554,240B;23GiB was available before submission.
Actual emitted roots are hrtimer_nanosleep135 and do_nanosleep80BPF
instructions. Both contain the proposed876-instruction sleeper helper;
the root-to-helper call relocations are0x1d0 and0xa0 respectively, and its
expiry-time ktime_get relocation is0xa48. Both selected targets remain
text_target=true. The merged package has1026entries, with all other target,
program and tier plan fields equal to the existing control. Actual guest
loading and the proposed branch's execution remain unobserved.

The actual original40-arm command with the new package passes host prepare,
four previews and all14staged shell parses. Its plan is identical to the
previous cohort after normalizing only the output directory. The runner,
commands, map-create holders and global ten-root bootstrap are reused.
No standalone observation guest or extra pilot is added.

The ROS2 [periodic sleep implementation](https://raw.githubusercontent.com/ros-controls/ros2_control/5.18.1/controller_manager/src/sleeping_policies.cpp)
manages overruns before calling sleep_until. Consequently a late loop does
not imply an already-expired kernel timer: deadlines can expire during
entry/enqueue, but the frequency is unknown. The new helper also costs more
instructions than the old Native start boundary. Both facts can erase the
expected benefit; no new timing-path counter is added to resolve them.
Retained00-native-process/00-aot-process logs each record one successful
FIFO setup and no failure, not a new branch-execution witness. Compilation
and preparation receipts are retained beside producer-summary-2643.json.

2650/trial1795952692252903383 starts11:44:52UTC on2a2e0910a8,
VERIFY/kvm8GiB reference with12GiB address-space limit;26GiB is available
before submission. The actual Running task command names that exact request,
lane,group and working directory. This is the sole new implementation
cohort: the same original40plans and commands, new two-root loop version,
and unchanged bootstrap/map-create holders. Both packages stay fixed until
the job ends. No guest result, branch hit or performance improvement is
claimed from selection. The selected request is retained beside
scoped-selection-2650.json. Terminal collection will retain all40rows,
missing observations, loop findings, positions, controller statuses and host
contention before comparing the requested metrics with1725 and2009.
