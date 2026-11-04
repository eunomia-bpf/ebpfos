# Removing a notifier link is not callback quiescence

An empty notifier head prevents new dispatch through that link, but an
already-entered callback may still sleep and later modify state. Its unregister
join remains a lifetime obligation. [Evidence](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md).

## What happened

On 2026-10-10, [12cf8768](https://github.com/eunomia-bpf/ebpfos/commit/12cf87684d5d2260fa79a1370fa739d12607caa8)
published the complete run and retained failed attempts.

The [native KVM prototype](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/README.md)
held one callback asleep while unregistering it from blocking and SRCU
notifier chains. All 32 final cases waited for that callback to finish.
SRCU first removed the entry: a second notification returned without a
callback while the old callback remained active. Blocking kept the entry
linked until its reader finished and made the second notification wait.

In all cases the old callback changed staged atomic state from 100 to 101
before unregister returned. An empty SRCU head therefore did not establish
that old code had stopped or lost authority to modify state. The component
runtime's effect ledger must preserve this unregister join before retiring
code or changing state that the old callback may still use. A surviving
notifier block also retained its callback address after unregister.

See [analysis](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md)
and [CSV](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/measurements.csv).
Raw `results/px1-notifier-sleeping-unregister-20261010d/` is the complete matrix;
`...20261010a/`, `...b/`, and `...c/` retain a build collision and two incomplete
fixture runs. Unregister latencies include observation, deliberate holds and
scheduling: 8.755–27.176 ms blocking, 3.396–28.329 ms SRCU. These are bounded
native measurements with code/storage kept resident, not generic performance
costs, eBPF admission or actual code retirement.

## Root cause

Blocking notifier readers hold the chain rwsem across the callback, so
unregister's writer waits before unlink. SRCU unregister unlinks first, then
waits for existing SRCU readers. The [source explanation](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md)
accounts for the different intermediate head states; internal grace-period
work was not independently traced.

## Options and trade-offs

Using head emptiness as retirement is cheap and contradicted by all 16 SRCU
cases. Honoring the actual unregister join costs waiting for old callbacks,
including their remaining writes, while preserving Linux's protocol and the
[design's effect-ledger/state obligations](../../docs/design.md). Switching to a
different chain kind would change dispatch and synchronization semantics.
Clearing a stored callback before the join would require a separate source
argument and cannot remove an active frame. Native timings include deliberate
holds and observation waits; no runtime speedup or stock-admission gain follows.
[Measured choices](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md).

## Decision and rule location

[Design Runtime and Switching](../../docs/design.md) owns effects and code lifetime.
The [prototype](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/README.md)
records native evidence, with no implemented migration or verifier rule.

## Notice it early

Hold an already-entered callback, inspect chain reachability, issue a late
notification and observe writes before unregister returns. Track surviving
callback fields separately from active frames. [Observed phases](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/measurements.csv).

## Related lessons

The initial helper name `start_thread` also collided with Linux's x86
process-entry declaration. Rename private fixture helpers rather than
changing native interfaces. The [completion lesson](px1-completion-token-second-wait.md)
explains the separate timeout observed and corrected before the final run.

[Fixture helper collision](fixture-helper-collided-with-linux-entry.md),
[descendant registrations](px1-release-work-descendant.md),
[robust compensation](px1-notifier-robust-rollback.md).
