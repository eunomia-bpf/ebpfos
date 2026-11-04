# Unacknowledged signals did not establish the measurement phase

Sending a phase-change signal is not evidence that the receiver has changed its counters before timing begins. Ignoring the control command’s status further permits setup work to be classified as measured work.

## What happened

The [July 28 readdir implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation-review.md) found unacknowledged FUSE phase signals while upstream FxMark ignored profile-command status. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation.md) replaced them with a Unix-domain request/reply channel: the daemon changes phase before acknowledgement, with exactly one measured transition, one after transition and no invalid command. Host and KVM checks exercised that protocol; the [preflight review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-preflight-result-review.md) reports every FUSE cell passing those relations at `results/experiments/fxmark-readdir-preflight/20260729T081348Z-fxmark-readdir-preflight-v3/`. No quantified pre-repair phase contamination run is reported.

## Root cause

The collector treated control submission as control completion. Review identified the race and ignored-status gap.

## Options and trade-offs

An acknowledgement adds a small control exchange outside timing and establishes ordering. Signals are cheap but need another completion relation. Keeping all-phase totals avoids missing counts but does not attribute measured work; polling needs a deadline and can blur boundaries. A stock-admitted program does not establish daemon phase order. The control repair preserves the tested operation and measurement scope without adding a product admission protocol.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns actual failures and useful checks; [design Measurement](../../docs/design.md) owns honest workload and timing scope. These orchestration repairs change neither Linux semantics nor stock verifier acceptance and prove no present product speed.

## Notice it early

Delay or reject a phase-control request and check that timing cannot start on submission alone. Observe receiver completion before taking resource snapshots.
