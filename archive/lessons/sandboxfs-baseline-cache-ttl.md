# An unused post-destroy lookup had disabled the baseline’s normal cache

A comparison can disadvantage its baseline by demanding extra behavior the measured application never uses.

## What happened

On 2026-08-08 [6700791b](https://github.com/eunomia-bpf/ebpfos/commit/6700791b) restored sandboxfs’s upstream 60-second metadata TTL. [The protocol audit](https://github.com/eunomia-bpf/ebpfos/blob/6700791b/docs/tmp/2026-07-28-sandboxfs-0.2.0-protocol-audit.md) explains that unique sandbox IDs and no post-destroy access made immediate lookup/readdir disappearance unnecessary. This was a harness repair, not a measured speedup.

## Root cause

An added teardown oracle forced caching off on the timed action path, despite acknowledged destroy plus final unmount satisfying this workload.

## Options and trade-offs

Keeping the extra check seemed stricter but changed baseline cost. Retaining upstream TTL, matching acknowledgements, unique IDs and final unmount preserved the application contract at little effort. A workload reusing destroyed IDs would need different reasoning. Stock verification is unchanged; P4/P6 require fair, source-matched conditions.

## Decision and rule location

The historical sandboxfs arm uses its normal TTL. [Design Performance](../../docs/design.md) owns faithful native comparisons.

## Notice it early

Map every comparison predicate to an application observation or actual resource leak; check whether it changes baseline configuration inside the timer.

## Related lessons

[performance attribution](performance-attribution.md), [unnecessary admission gates](unnecessary-admission-gates.md).
