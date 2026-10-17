# Kernel timer deletion drained a callback but left rearm valid

Draining current execution and disabling future timer arms are separate Linux operations. A removal that waits for an old callback may still allow later reuse, while an asynchronous shutdown can close reuse with old code still running.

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

## Root cause

Draining current execution and closing future producers are separate
retirement obligations. Synchronous deletion preserves timer reuse;
shutdown closes that reuse, with its asynchronous variant leaving old
execution alive. The compiler must preserve the source operation's meaning;
using a stronger shutdown for every deletion changes reuse behavior.
An effect ledger must also account for producer work that still owns code
or payload even if its timer arm will be ignored.

## Options and trade-offs

Deletion preserves reuse but requires retirement to close other producers separately. Shutdown closes this timer's future arms, and its synchronous form also drains present execution; substituting it for ordinary deletion changes Linux behavior. Asynchronous shutdown has low observed call cost but cannot authorize immediate reclamation. Synchronous draining adds waiting and lock/dependency obligations. These options fit [Design P4/P5](../design.md) only with the source operation and whole-call protocol preserved; the module supplies no stock-verifier or compiled performance result.

Synchronous calls took 11.450–34.865 ms, including a controlled 10 ms
release and guest scheduling; asynchronous calls took 0.080–0.110 us
including clocks. These are not retirement bounds. The later producer here
was a direct caller, not queued work. PREEMPT_RT, lock cycles, timer/workqueue
cycles, BTF migration and actual code reclamation were not tested.

This adds kernel API evidence to the [POSIX timer rearm lesson](px1-timer-rearm-after-disarm.md)
under [effect retirement](effect-ledger-retirement.md) and
[design P4/P5 and Safety](../design.md). No product implementation
was changed. Code and state remained valid until final synchronous cleanup.

## Decision and rule location

[Linux timer.c](../../kernel/kernel/time/timer.c) owns the distinct deletion/shutdown APIs. [Design Safety/P5](../design.md) owns producer closure and code retirement; [AGENTS.md](../../AGENTS.md) owns honest native/compiled scope. The effect ledger must retain the source inverse's meaning and account for other active producers.

## Notice it early

Test a later arm after synchronous removal and an active old callback after asynchronous shutdown. Observe pending state, stored function and actual execution as well as return values. A NULL callback field or return zero alone proves neither quiescence nor the arm's outcome.

## Related lessons

[POSIX timer rearm](px1-timer-rearm-after-disarm.md), [running callbacks](px1-posix-timer-running-callback.md), [work-request ownership](px1-work-enqueue-not-request.md), [effect retirement](effect-ledger-retirement.md).
