# The FUSE directory callback ignored continuation offsets

A directory larger than one FUSE reply needs the callback to resume at the supplied offset. Returning zero offsets and restarting enumeration cannot establish a complete equivalent directory view.

## What happened

The [July 28 plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-plan-review.md) found the callback ignoring supplied offsets and passing zero to every filler call. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation.md) added seekdir/telldir continuation and propagated directory errors. Host validation enumerated all 8,192 names across multiple requests, then the [preflight review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-preflight-result-review.md) reported exact name-bitmaps and lower identity passing under `results/experiments/fxmark-readdir-preflight/20260729T081348Z-fxmark-readdir-preflight-v3/`. The report does not identify a separately executed pre-repair truncation run.

## Root cause

The passthrough callback omitted the underlying iterator’s continuation contract. Review identified the defect before the corrected KVM comparison.

## Options and trade-offs

Forwarding the real directory cookies preserves the lower iterator with modest implementation work. Buffering an entire directory can simplify replies but adds memory, synchronization and mutation semantics. A small-directory-only fixture hides the missing contract. Correct offsets preserve the tested Linux directory behavior and strengthen baseline fidelity without changing stock verification; they are a correctness prerequisite, not evidence of a speedup.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns honest patched-source identities and actual observations; [design Measurement](../../docs/design.md) owns comparable source work. These historical native/FUSE/namei tests supply no closure-complete Linux compiler result.

## Notice it early

Use a directory larger than a reply and a small client buffer. Check every unique expected name across resumed calls, including EOF and error propagation.
