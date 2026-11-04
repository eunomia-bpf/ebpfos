# An analyzer failure rewrote completed collection as failed

Expensive guest collection and repeatable analysis have separate failure boundaries. Rewriting a completed raw run after an analyzer error obscures which operation failed and complicates recovery.

## What happened

The July 28 [lifecycle repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-raw-analysis-lifecycle-separation.md) records Agent workspace and FxMark analysis rewriting otherwise valid raw collection to failed, while other runs stayed running until figure generation succeeded. It changed completion to mean validated collection, then ran analysis separately. Three-suite host regressions forced an analyzer failure and verified the completed run.json remained unchanged; existing published raw data was reanalyzed without new KVM execution. See also the [July 27 JSONL failure](pretty-json-in-jsonl.md) for the actual twenty-boot collection followed by parser failure.

The August 1 [portal review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation-review.md) records later lifecycle drift: it required analysis before overall completion, contrary to the July shared collection/analysis split, and still left a root mutable after the finalizer/analyzer failed. Run 20260801T113049Z-3ee783a completed both guests but failed all-thread resource subtraction; a manual terminal label was not emitted by the recorded target. Review excluded it from paper evidence and the forward source caught finalization/analysis failures automatically. A single overall experiment verdict can remain pending until analysis, but collection completion and analysis failure must remain separately visible; neither convention makes failed interpretation a successful result.

## Root cause

The status field covered two different operations, and derived outputs were published before complete analysis had been validated.

## Options and trade-offs

Separate collection and analysis status preserves failures and permits inexpensive replay. A temporary sibling analysis directory followed by replacement protects the prior complete report at modest disk/implementation cost; it does not require copying canonical IR or images. Recollecting every time wastes KVM effort and changes samples. Leaving collection complete cannot make failed analysis a successful performance verdict. Today’s Linux fidelity and stock admission remain separately observed facts.

## Decision and rule location

The historical shared lifecycle became collect, finalize, complete, analyze, report, with staged derived output. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own accurate observation and verdict scope; obsolete provenance gates in that old implementation are not reinstated.

## Notice it early

Fail an analyzer after it writes one partial output. Confirm the raw status and files remain intact, the analysis command fails, and the previous complete derived report survives.

The [binding/replay documentation review](../history/data/lessons-bindings-and-replay-review-20261010.md) retains a later extraction-path recurrence. Documentation validation had passed when a temporary CSV extraction script requested a summary with the wrong `bindings-and-ownership` suffix instead of `bindings-and-replay`. The [retained failure and repair](../history/data/lessons-bindings-and-replay-review-20261010.completion.csv) records FileNotFoundError and the corrected input path. It is an extraction failure after source collection, rather than failed compiler/guest execution or invalidation of the completed documentation check. No new KVM collection was needed.
