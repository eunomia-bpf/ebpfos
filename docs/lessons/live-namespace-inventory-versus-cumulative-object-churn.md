# Live directory snapshots were counted as cumulative object creation

A namespace snapshot counts objects still visible at observation time. It cannot recover all objects created and deleted earlier, especially when publication removes an old generation.

## What happened

The August 7 [ConfigMap plan review](https://github.com/eunomia-bpf/ebpfos/blob/5657e577/docs/tmp/2026-08-07-kubernetes-configmap-quantitative-plan-review.md) rejected cumulative object-churn claims based on post-state inventories after AtomicWriter removed old timestamp trees. The plan preserved each live timestamp-tree observation before the next audit write could remove it and described the quantity as live visible objects. Round 2 still found a table labeled objects created and corrected it. These were specification findings before a new guest result, not measured creation totals.

The August 8 [formal review](https://github.com/eunomia-bpf/ebpfos/blob/94f21a66/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-formal01-result-review.md) records 400 separate AtomicWriter materialization audits. At 256 paths it distinguishes 765 newly materialized source payload files from namei_ext’s 510 lower-generation files plus 256 regular placeholders. Thus fewer payload bytes did not mean fewer regular objects (766 versus 765). Raw: results/experiments/kubernetes-configmap-quantitative/20260808T142207Z-w4-quantitative-formal01/. These explicit creation observations add scoped evidence absent from a final live snapshot.

## Root cause

The report conflated a state quantity with event history. Deleted objects were absent from later inventories by design.

## Options and trade-offs

Publish live counts honestly at low effort. Instrument creation/removal events to measure cumulative churn, with source/instrumentation effort and possible timing perturbation. Reconstructing events from final paths alone cannot establish deleted history. Per-state audits can capture visible materialization separately after the timing matrix. These choices preserve ordinary Linux publication semantics; verifier admission supplies no accounting history and no runtime speed is established.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own matched measured work. The historical table was narrowed to live namespace inventory. Current compiled replacement must distinguish retained state from effects that occurred and were retired.

## Notice it early

Use a lifecycle that creates and then deletes a generation. Ask whether the proposed count describes live objects, unique identities or all creation events, and preserve the corresponding observations.
