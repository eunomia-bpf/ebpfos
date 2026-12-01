# Stop callback producers before draining their consumers

Cancelling a work item while its timer could still queue it allowed a callback to arrive after the consumer was drained. Safe retirement needed producer shutdown before consumer cancellation, followed by release of retained callback addresses.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

Cancelling a work item did not prevent its timer from queuing it afterwards
(one deterministic callback). Timer shutdown, work cancellation, wait
removal and callback-address release left zero late calls/registrations and
allowed native module unloading. Removal took 10.13 ms.
Evidence: `results/px1-ledger-20261010c/console.log.gz`.

`timer_shutdown_sync` clears the timer function on this kernel; work and wait
containers kept two raw addresses. Detached wait membership is recorded separately in the related lesson. `docs/design.md` Safety
owns the effect-ledger requirement. This tests three declared effects only.

## Root cause

The timer was still a producer after work cancellation, so it could queue a fresh callback.

## Options and trade-offs

Cancelling only the consumer is cheap but leaves late effects. Stopping producers before draining consumers adds dependency-order effort and preserves Linux callback multiplicity. Clearing retained addresses is separate from list removal. The native three-effect result is bounded; compiled effect discovery, stock admission and full retirement remain P5 obligations.

## Decision and rule location

[Design Safety](../../docs/design.md) owns the requirement to retire callback holders and account for their source effects; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution evidence. Producer-first shutdown repairs this bounded diagnostic; automatic compiled discovery of all producers remains a separate obligation.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Inject a producer event after consumer cancellation and inspect all remaining code holders.

## Related lessons

[effect ledger retirement](effect-ledger-retirement.md), [detached wait membership](detached-wait-membership.md).
