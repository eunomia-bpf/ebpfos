# A failed state read was replaced with plausible zeros

A failed diagnostic read must remain unknown. Filling it with zeros makes a transport failure indistinguishable from a valid initial epoch with no activity.

## What happened

On 2026-09-22 [commit 185279a0](https://github.com/eunomia-bpf/ebpfos/commit/185279a0) found the monitor replacing a short read or geometry mismatch with 38 zero words. The retained four-vCPU run `results/selfhost-successor-busybox-echo-kvm-ee7-x5` genuinely reported zero epoch/commits/rollbacks, so fabricated zeros would have looked identical. The fix reported distinct read failures and used OBSERVED or NOT_EXERCISED for actual transaction counters.

## Root cause

The fallback erased the distinction between missing observation and valid zero state; the commit’s retained run demonstrates the ambiguity.

## Options and trade-offs

Zero-fill keeps reports flowing but invents execution evidence. Explicit read failure costs a retry or another diagnostic and preserves honest attribution. A completed workload may coexist with an unobserved replacement; neither should imply the other. This affects reporting effort, not Linux semantics, stock admission or demonstrated runtime speed.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own raw observation and bounded claims; the monitor fix was closed historically.

## Notice it early

Inject truncated and wrong-sized reads alongside a genuine all-zero state. Require distinguishable reports, and keep the original transport failure.
