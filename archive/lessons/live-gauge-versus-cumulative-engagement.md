# A live KCSAN gauge was counted as cumulative activity

A resource gauge can start and end at zero despite substantial intervening activity. Subtracting its endpoints does not measure how often the instrument ran.

## What happened

The July 31 [second target-lifetime review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-concurrent-target-lifetime-implementation-review.md) found used_watchpoints treated as a cumulative KCSAN counter. The repair required a positive setup_watchpoints delta for engagement while retaining used_watchpoints as a nonnegative live gauge. A zero-to-zero gauge regression passed. This corrected host validation before KVM admission; it did not establish race freedom or a successful sanitizer experiment.

## Root cause

The checker confused currently allocated watchpoints with watchpoints set up over time. The report explicitly distinguishes the two quantities.

## Options and trade-offs

A cumulative activity counter answers the engagement question cheaply when its scope is understood. A time series of the live gauge can show occupancy but costs sampling and still does not count all events. Instrumenting every event improves detail at perturbation cost. Neither engagement nor a clean finite sanitizer run proves Linux race freedom; stock admission is a separate safety obligation, and instrumentation is not product performance.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own honest bounded observations. Historical validation separated gauge and cumulative meanings. Current compiler safety cannot be inferred from an instrument being enabled.

## Notice it early

Read the counter implementation and units before using a delta. Include a case that allocates and releases all resources, returning the live gauge to its initial value.
