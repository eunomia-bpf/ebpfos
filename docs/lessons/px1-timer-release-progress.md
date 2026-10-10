# A timer-dependent release helper delayed an in-flight timer test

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
