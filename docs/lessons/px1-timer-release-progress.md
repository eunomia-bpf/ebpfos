# A timer-dependent release helper delayed an in-flight timer test

A switching test’s release mechanism depended on another timer wakeup.

## What happened

On 2026-10-10 the prototype lane recorded:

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

This lessons lane did not rerun its reported KVM experiment.

## Root cause

The recorded report infers timer-wakeup dependence as one possible explanation; host scheduling and untraced timer migration remain alternatives.

## Options and trade-offs

Sleeping helpers are easy to implement but can depend on the subsystem whose progress the test is holding. A runnable clock-deadline helper avoids that dependency with more test scheduling work, but one completed run proves no latency bound. Holding a real task reference avoids an independent lifetime hazard; none was observed. P5 needs independent compiled handover progress, actual stock admission and faithful source contexts.

## Decision and rule location

[Design Safety and P4/P7](../design.md) owns the context, whole-call and independent-progress requirements; [AGENTS.md](../../AGENTS.md) owns honest bounded evidence. This native diagnostic adds no product path or verifier rule.

## Notice it early

Identify the progress dependency of the release path and keep failed watchdog evidence.

## Related lessons

[execution context](execution-context.md), [px1 entry gate existing sleepers](px1-entry-gate-existing-sleepers.md).
