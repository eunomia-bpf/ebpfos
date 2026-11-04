# A virtual PID did not identify a fresh checkpoint restart

Checkpoint software can preserve the application-visible process ID across restart. PID inequality therefore cannot establish that a new restore instance actually ran.

## What happened

The July 28 [checkpoint plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-checkpoint-restore-plan-review.md) rejected PID inequality as a restart oracle because DMTCP virtualizes getpid. It required an external controller to launch a separate restart instance and a positive DMTCP restart count. The [implementation status](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-checkpoint-restore-implementation-status.md) retained failed preflights rather than claiming successful full restore. The PID mistake was found in the plan, not an observed accepted false restart.

## Root cause

The proposed oracle used an application-level identity intentionally preserved by the checkpoint mechanism as proof of external process freshness.

## Options and trade-offs

Observe restart through the external launcher and the mechanism’s restart state, at small orchestration effort. PID inequality is cheap but contradicts transparent checkpoint semantics. Disabling PID virtualization changes the source behavior being studied. File/content/progress oracles are still needed for restored state; neither process identity nor stock admission proves them. Today’s compiled runtime replacement must preserve Linux process state and observe actual continuation, not inherit DMTCP-specific identity rules. No speed result follows.

## Decision and rule location

The historical plan’s instance oracle was corrected; successful general checkpoint/replacement execution was not established by that repair. [Design Execution and Measurement](../../docs/design.md), [switching proof scope](switching-proof-scope.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own continuation and bounded claims.

## Notice it early

Ask which identities the mechanism promises to preserve. Record the external launch and a restored-state transition before concluding that restart occurred.
