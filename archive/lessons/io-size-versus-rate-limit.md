# An I/O request exceeded the driver's rate-limited progress budget

A live-driver oracle can stall before it exercises replacement if one request is larger than the driver's per-tick allowance. Increasing the guest timeout alone does not establish that the callback or component is wrong.

## What happened

On 2026-10-01 [9832a7ec](https://github.com/eunomia-bpf/ebpfos/commit/9832a7ec) and [the bandwidth record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/bandwidth-summary.md) retain oversized-I/O stalls in `results/m3-restricted-bw-live-20261001a/` and `...20261001b/`. With `null_blk` at `mbps=1`, the corrected fsynced writes made each request fit the roughly 20-KiB tick allowance while the complete phase exceeded it, exercising the timer's queue wake. The final `...20261001c/guest.log` records one component timer entry in hard IRQ context, zero faults, successful fault/native-return phases and guest exit zero. These are historical native-route observations, not current all-eBPF execution.

## Root cause

The report identifies oversized requests as the workload stall. Inference: the request shape prevented the intended progress boundary from being tested. It does not identify a verifier rejection or establish every throttled scheduling path.

## Options and trade-offs

Removing throttling makes the test easier but removes its queue-wake obligation. Larger timeouts consume shared resources without correcting request eligibility. Smaller individual requests with a phase large enough to exhaust the allowance preserve Linux's configured behavior and test wake/progress at modest fixture effort. They do not justify imposing a compiler length cap on valid I/O. Performance comparisons still need the same request sizes and rate in both arms; this oracle measured correctness rather than speed. Today's compiled driver must preserve the full timer/queue protocol under stock admission.

## Decision and rule location

The historical oracle changed its request size and retained both failed runs. [Design compilation and measurement](../../docs/design.md) requires faithful source effects and matching workload evidence; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest KVM results. No runtime rate policy or verifier relaxation follows from this test repair.

## Notice it early

Calculate one request's size against the driver's configured allowance before interpreting a hang. Observe actual queue progress and ensure the complete phase crosses the throttling boundary.
