# The FUSE baseline cached more than the focal policy objects

A complete paired benchmark can still compare different caching domains rather than the intended policy-placement cost.

## What happened

The 2026-08-07 review in [7f8418a1](https://github.com/eunomia-bpf/ebpfos/commit/7f8418a1) rejected twenty completed KVM boots despite all 1,000 measured launches passing their output oracle. A long-lived FUSE view cached the executable and non-policy paths over uncached 9p; namei_ext walked 9p directly. Major faults were 31 versus 4 on every measured launch. Raw: `results/experiments/spindle-staging-rq2/20260808T065224Z-w6-rq2-formal01/`.

The August 7 [formal02 failure](https://github.com/eunomia-bpf/ebpfos/blob/2812ef3e/docs/tmp/2026-08-07-spindle-rq2-formal02-failure.md) records both arms on common tmpfs and zero major faults in the completed namei arm, compared with 31 per launch before repair. That incomplete pair supplies diagnostic attribution only. The [formal04 review](https://github.com/eunomia-bpf/ebpfos/blob/9838f35a/docs/tmp/2026-08-07-spindle-rq2-formal04-result-review.md) subsequently accepted the repaired complete comparison and found latency ratio 1.0104 [0.9668, 1.0491], crossing parity. Raw: results/experiments/spindle-staging-rq2/20260808T084214Z-w6-rq2-formal04/. Correcting the confound did not establish a performance win.

## Root cause

The baseline changed the backing/cache behavior for more than the focal 47 objects. Alternating condition order did not remove that systematic scope difference.

## Options and trade-offs

Matching the lower guest-local filesystem and cache scope costs setup work but isolates the intended comparison. Reporting the observed wall/CPU difference as a diagnostic is valid; attributing it to policy speed is not. Stock verification and Linux source semantics remain unchanged. P4/P6 require matched workload conditions; passing correctness alone does not validate timing.

## Decision and rule location

The historical review withdrew performance credit and prescribed a matched lower filesystem. [Design Performance](../../docs/design.md) owns the current faithful-native comparison.

## Notice it early

Compare major faults and the paths intercepted by each arm, including executable and non-focal opens, before interpreting a latency ratio.

## Related lessons

[benchmark storage backing](benchmark-storage-backing.md), [performance attribution](performance-attribution.md), [fuse invalidation visible state](fuse-invalidation-visible-state.md).
