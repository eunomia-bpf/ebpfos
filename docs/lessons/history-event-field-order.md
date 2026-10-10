# A successful open was emitted with the wrong result fields

An operation can succeed while its evidence record assigns the result, device and inode to the wrong fields. A valid JSON object then describes a different outcome and can corrupt an independent history checker.

## What happened

The July 31 [target-lifetime review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-concurrent-target-lifetime-implementation-review.md) records a local audit finding successful OPEN arguments passed to the history emitter in the wrong positions. The repair recorded zero result plus observed device/inode after descriptor and identity validation. The same report describes host compilation and analyzer checks before KVM admission; it claims no executed guest result for the defective record.

## Root cause

The positional emitter call mismatched its field contract. This is the explicit reported defect, distinct from event-order and process-shared counter problems.

## Options and trade-offs

A named record or narrow typed emission helper reduces argument swaps at modest reporting effort. Positional generic emission is compact but requires checking each call against its schema. Independently compare emitted values with the descriptor observations before analysis. These repairs preserve Linux object semantics without changing stock acceptance; they establish evidence fidelity rather than a speed improvement.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns bounded observations; [design Measurement](../design.md) separates actual compiled execution from diagnostic instrumentation. The historical raw response was corrected; source identity and outcome must remain observations rather than expected constants.

## Notice it early

Use objects with distinct nonzero device/inode values and inspect the raw response fields. Check the emitter contract at every call site before trusting parseability.
