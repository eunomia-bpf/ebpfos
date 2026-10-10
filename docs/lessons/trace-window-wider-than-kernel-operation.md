# Broad trace markers overstated concurrent target resolution

An event between userspace markers can occur before the kernel update begins, and an entry probe can observe a lookup that later fails. Neither establishes successful resolution during the actual update.

## What happened

The July 31 [target-lifetime implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-concurrent-target-lifetime-implementation-review.md) found writer markers covering target open and command formatting as well as control write, an entry-only resolution probe, and open responses delayed by descriptor checks. Repairs used a separate immediate open-return event, entry/return probes around the in-kernel control write and a resolve return probe requiring rcu_walk=true and result zero. Negative controls rejected success in the marker-to-kernel gap and failure inside the kernel interval. Host builds and 27 analyzer tests passed; later [preflight01](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight01-failure-and-deterministic-repair.md) exposed the different [old-borrow retirement obligation](borrowed-target-overlap-oracle.md).

## Root cause

The observation interval included preparation and post-operation checks, while the branch counter omitted the operation’s result. The review explicitly distinguishes markers used for association from boundaries used for concurrency.

## Options and trade-offs

Broad markers and entry probes cost little but support only entry/association claims. Exact kernel boundaries and successful returns add instrumentation effort and scheduling disturbance while retaining the actual Linux operation. Deterministically holding an old borrower tests retirement separately. None proves that an entire open remains in RCU mode, general race freedom, stock acceptance or performance.

## Decision and rule location

The historical instrumentation was repaired and the selected-target mechanism retired. [Design P4/P5 and Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own operation fidelity and evidence scope.

## Notice it early

Draw preparation, kernel entry, successful return and post-return validation separately. Reject an event in the preparation gap and a failed operation inside the nominal window.
