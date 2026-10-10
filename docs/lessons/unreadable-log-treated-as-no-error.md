# An unreadable error log was treated as containing no error

A log search needs to distinguish no matching error from failure to read the log. A Boolean helper returning false for both can let an unobserved reload error pass.

## What happened

The July 28 [service-rotation implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-implementation-review.md), round 2, found log-tail I/O failures still returning false after reload severity checks had been expanded. The repair used a tri-state result and required every caller to propagate negative I/O errors. The reviewer confirmed the repair with host analyzer and C static checks before admitting a dependency preflight. This was a false-pass hazard found in review, not an executed unreadable-log acceptance.

## Root cause

The helper collapsed observation failure into the valid no-match result. The report explicitly identifies the resulting successful-reload interpretation.

## Options and trade-offs

Return success/match/error separately, with modest interface and caller effort. Treating every unreadable log as a workload failure preserves conservative evidence but must identify it as an observation error. Ignoring logs is legitimate only after narrowing the claim and retaining independent actual service outcomes; it cannot establish absence of reload errors. This repair changes no Linux source semantics or stock admission and supplies no latency improvement.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual observed stages and bounded scope. The historical log reader propagated I/O failure. Current product safety cannot depend on a failed observer being reported as success.

## Notice it early

Inject open, seek and read failures, including a log rotated between observations. Check that each caller reports unavailable evidence rather than no diagnostic.
