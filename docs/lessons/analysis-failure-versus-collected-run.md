# An analyzer failure rewrote completed collection as failed

Expensive guest collection and repeatable analysis have separate failure boundaries. Rewriting a completed raw run after an analyzer error obscures which operation failed and complicates recovery.

## What happened

The July 28 [lifecycle repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-raw-analysis-lifecycle-separation.md) records Agent workspace and FxMark analysis rewriting otherwise valid raw collection to failed, while other runs stayed running until figure generation succeeded. It changed completion to mean validated collection, then ran analysis separately. Three-suite host regressions forced an analyzer failure and verified the completed run.json remained unchanged; existing published raw data was reanalyzed without new KVM execution. See also the [July 27 JSONL failure](pretty-json-in-jsonl.md) for the actual twenty-boot collection followed by parser failure.

## Root cause

The status field covered two different operations, and derived outputs were published before complete analysis had been validated.

## Options and trade-offs

Separate collection and analysis status preserves failures and permits inexpensive replay. A temporary sibling analysis directory followed by replacement protects the prior complete report at modest disk/implementation cost; it does not require copying canonical IR or images. Recollecting every time wastes KVM effort and changes samples. Leaving collection complete cannot make failed analysis a successful performance verdict. Today’s Linux fidelity and stock admission remain separately observed facts.

## Decision and rule location

The historical shared lifecycle became collect, finalize, complete, analyze, report, with staged derived output. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own accurate observation and verdict scope; obsolete provenance gates in that old implementation are not reinstated.

## Notice it early

Fail an analyzer after it writes one partial output. Confirm the raw status and files remain intact, the analysis command fails, and the previous complete derived report survives.
