# Clearing drain state suppressed the final reader's wakeup

An aborted drain can leave a drainer sleeping until outstanding calls finish. Testing the current `draining` flag before waking it loses the notification after abort clears that flag, even when the last acquisition has exited.

## What happened

On 2026-10-03 the [S gate record](https://github.com/eunomia-bpf/ebpfos/blob/83e5f698/experiments/s-composed-perf/README.md#avoiding-empty-gate-wakeups-eleven-provider-measurements) rejected an uncommitted `draining && acquired == 0` optimization. The four-vCPU KVM fixture retained `abort=1 waiting=1 finished=0` in `results/s-composed-perf-20261003/gate-abort-prototype/console.log`. Final kernel `0e7d46a0a` instead woke an actual waiter when the final acquisition exited, using upstream `wq_has_sleeper()` and its waiter-publication barrier. [83e5f698](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698) records 16 normal and 16 pending-abort drain checks and ten runtime fixtures passing; raw `gate-sleeper-thirteen-{drain,runtime}/` under that results directory. These bounded checks do not prove arbitrary switching liveness.

## Root cause

The record identifies an aborted pending drain whose waiter survived clearing the admission flag. Inference: the optimization used admission state as a proxy for wait-queue membership, although their lifetimes differed.

## Options and trade-offs

Unconditional wake-queue inspection is straightforward but costs locking on empty queues. Conditioning on `draining` is cheaper and loses Linux-style wait progress. Testing actual waiter presence with the upstream ordering preserves the observed notification at less empty-queue cost; ordering cannot be removed merely because a flag appears false. Replacing counted non-sleepable holds with an RCU grace period was another later era choice, with context and lifetime obligations of its own. These were native substrate measurements, not stock admission gains. Today's compiled runtime must preserve the same wait and abort semantics under stock verification; no native drain executor is carried forward. Performance requires matched measurements rather than extrapolating this fixture.

## Decision and rule location

The final historical gate retained the final-reader wake after abort. [Design Switching and Safety](../../docs/design.md) owns drain, recovery and source behavior; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest scope. The native gate is retired; complete compiled switching and its liveness remain open.

## Notice it early

Hold a real acquisition, put the drainer to sleep, abort before the final release, then verify that release wakes the still-registered waiter. Observe both queue membership and admission state.
