# Four CPU workers did not necessarily execute concurrently

Starting four pinned processes independently does not establish four-way overlap. Pooled per-CPU batch timings can describe mostly separate execution and misstate the contention being measured.

## What happened

On 2026-10-03 [626141ee](https://github.com/eunomia-bpf/ebpfos/commit/626141ee) retained a nineteen-provider patched-entry guest whose four worker intervals had no common overlap. [4ddf6724](https://github.com/eunomia-bpf/ebpfos/commit/4ddf6724) made the parent wait for all four pinned workers to open their call devices and report readiness, then release them outside the measured intervals. The [complete record](https://github.com/eunomia-bpf/ebpfos/blob/4ddf6724/experiments/s-composed-perf/README.md#coordinated-four-cpu-starts-and-the-growing-twenty-provider-set) retains common intervals of 69.544–75.024 ms and start skew of 0.015–0.152 ms across four real KVM guests. Raw: `results/s-composed-perf-20261003/canonical-nineteen-{direct,sync}-{handler-a,patched-a,patched-b,handler-b}/`. Pooled handler/patched concurrent costs changed 1699.975/1845.567→2049.250/2294.714 ns after the protocol change; that movement was not a runtime optimization. Coordinated patching still raised concurrent cost 12.0%.

The July 29 [toolchain formal review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-toolchain-environment-formal-result-review.md) establishes an earlier, narrower limit: three boots observed paired starts of CPython 3.10/3.12 in distinct cgroups, but their barrier did not measure actual execution overlap. Raw: results/experiments/toolchain-environment/20260729T171551Z-toolchain-formal01/. The result supports paired views, switching and rollback for the observed states, not sustained concurrent intervals or performance. A readiness barrier coordinates release but does not replace intersecting actual operation intervals.

The July 29 kernel fixture has the same evidence limit: the [final-file implementation report](https://github.com/eunomia-bpf/ebpfos/blob/623fcce6/docs/tmp/2026-07-29-namei-ext-final-file-selection-implementation.md) includes concurrent target replacement among the 117 passing cases, but `expect_atomic_target_replacement()` in the [July 29 functional source](https://github.com/eunomia-bpf/ebpfos/blob/623fcce6/tests/functional/namei_ext_functional.c) forks a reader, performs 128 registrations in the parent, and sends a stop byte. The child checks one complete old or new payload before checking the stop pipe; there is no readiness acknowledgement, read count or interval record. Source inference: if the child first runs after all updates, one valid read followed by the stop byte still passes. This is an admissible schedule in the fixture, not a newly observed false pass. The test supports the values of reads actually performed; it does not establish a read overlapping publication, 128 overlapping reads, or an RCU borrower held across replacement. The helper uses ordinary open, read and close. The later [borrowed-target oracle](borrowed-target-overlap-oracle.md) addresses the more specific grace-period lifetime question.

## Root cause

The records directly identify absent four-way overlap. Inference: process launch and CPU affinity were mistaken for simultaneous execution; host scheduling and worker setup delayed different starts.

## Options and trade-offs

Independent launches are simple but need measured overlap before supporting contention claims. A readiness barrier outside the timer costs fixture work and avoids timing setup; it coordinates the beginning without synchronizing every call or eliminating host scheduling skew. Per-batch synchronization would measure a different workload and add overhead. Keeping all worker intervals and retained distributions supports honest comparison without changing source semantics or stock admission. Today's compiled-runtime performance claims need the intended concurrent workload, while Linux fidelity and verifier acceptance remain separate obligations.

For kernel replacement, a reader-ready acknowledgement improves launch coordination but still does not prove the critical overlap. Record actual read/update intervals for a stress claim, or hold a borrower at the precise lifetime boundary for a targeted control. Those options cost fixture work and test different properties; forcing synchronization into every product lookup would change the Linux workload being measured. These are available controls inferred from the [July 29 functional source](https://github.com/eunomia-bpf/ebpfos/blob/623fcce6/tests/functional/namei_ext_functional.c), not executions added to the historical result.

## Decision and rule location

The harness recorded readiness, release, start skew and actual common intervals. [Design Performance and Measurement](../../docs/design.md) owns matched native comparisons; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest raw results. No runtime synchronization or provenance gate follows from this test repair.

## Notice it early

Intersect actual worker start/end intervals before calling a result concurrent. Retain per-worker observations and compare launch protocols explicitly; CPU pinning alone supplies no overlap evidence.

The [October20 RT private/shared mapping run/CSV](../experiments/rt-live/shared-cow-views-20261020/analysis.md) needed the opposite timing condition: a manual feature diagnostic started while the last pricing guest was still active. The pair remains under `priced-2-refill/`, excluded from benefit comparisons; its isolated replacement gives 43.66% gain after 44.47% in the first pair. The replay script now places the diagnostic after all pricing pairs. A gap between guest processes does not establish that the paired run has finished.
