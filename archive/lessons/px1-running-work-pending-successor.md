# A sleeping work body could also have a pending successor

A running Linux work body and its pending successor are different holders of the same old callback and state. Modifying the future delay does not release the entered call, and joining only that call can omit the successor; treating modifications as distinct requests also loses the source's coalescing semantics.

## What happened

On 2026-10-10 [e013ed7f](https://github.com/eunomia-bpf/ebpfos/commit/e013ed7f) published
The [native KVM prototype](../../experiments/proto/archive/runtime/running-work-successor/README.md),
[analysis](../../experiments/proto/archive/runtime/running-work-successor/analysis.md) and adjacent
[36-row CSV](../../experiments/proto/archive/runtime/running-work-successor/measurements.csv)
cite retained compressed raw output under
`results/px1-running-work-successor-20261010a/`. Four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 ran a native module; no compiled eBPF
admission or execution was attempted.

While the old body was held on a completion, its pending flag was zero but
its running flag was set. A first `mod_delayed_work` returned false and
created a successor in all 36 cases. All 24 second modifications returned
true and adjusted that successor; each case still executed only two bodies.
After any timer expiry, all cases had running-plus-pending work but only the
first body entered. An unrelated item ran on a distinct worker in every case,
so the queue itself was not serializing all execution. Each successor ran
after release on the original worker; all 72 body entries retained their tags.

## Root cause

The [Linux non-reentrance contract](../../kernel/Documentation/core-api/workqueue.rst)
requires an unchanged callback, the same queue and no item reinitialization.
The [implementation](../../kernel/kernel/workqueue.c) checks work address and
callback function when deferring colliding work to its current worker.
Running execution does not carry the pending bit, leaving room for a future
invocation. Modification creates or updates that invocation, rather than
restarting or replacing the body already executing.

## Options and trade-offs

Waiting for the active call alone is cheaper and omits the measured pending holder. Tracking active and pending effects separately adds ledger/synchronization work and preserves Linux coalescing and lifetime. Keeping callback, queue and item identity unchanged retains the source's conditional non-reentrance guarantee; replacing any of them requires another source argument and control. Counting each modification as another required execution is simple but would invent work. The eventual compiled runtime must statically satisfy unchanged verifier lifetime/context rules while preserving these effects under [Design P3/P4/P5/Safety](../../docs/design.md). Native API latency includes clocks, polling and scheduling and is not a compiled switching cost or bound.

## Decision and rule location

An effect ledger needs both the active call and queued successor as holders
of old code/state. A future delay update does not release the active holder;
waiting for only the active body does not cover the successor. Source
coalescing also means repeated modification is not a count of distinct requests.
Changing a callback or queue invalidates the conditions used by this source
guarantee and was not tested here.

Final 50 ms delays held bodies for 50.858–53.793 ms. Release through successor
completion and queue flush took 62.37–6,530.97 us, including a retained outlier.
Clocks, polling and scheduling are included; no latency bound is established.
Counters/timestamps cover instrumented bodies, not every tail instruction;
flush and final cancellation supply the actual joins. Code/state stayed mapped.
Actual replacement, BTF migration and global reference discovery remain untested.
This extends [modification return semantics](px1-mod-delayed-work-return-contract.md)
and [work generations](px1-work-flush-generations.md), under
[design P4/P5/Safety](../../docs/design.md), which owns retirement of calls and effects. The control implements no product ledger or switching rule.

## Notice it early

Hold the first body after entry, inspect running/pending independently, then modify its successor twice. Allow unrelated work to run so an ordered queue cannot explain serialization. Inspect tags, actual entries and worker identity, and use final flush/cancellation to join returns: instrumented body-end counters stop before every tail instruction.

## Related lessons

[Modification returns](px1-mod-delayed-work-return-contract.md), [work flush generations](px1-work-flush-generations.md), [nested disabling](delayed-work-and-queue-retirement.md#px1-delayed-work-disable-depth), [timer-stage holders](delayed-work-and-queue-retirement.md#px1-delayed-work-timer-stage), [enqueue versus requests](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request).
