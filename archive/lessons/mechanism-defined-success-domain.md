# The mechanism defined its own successful workload class

A design cannot demonstrate useful coverage by defining eligible workloads as exactly those its mechanism can express. That makes the evaluation circular and can hide missing Linux behavior.

## What happened

The [July 9 stress test](https://github.com/eunomia-bpf/ebpfos/blob/761a9ebb/docs/tmp/2026-07-09-iter-refine-writing-idea-round-5-stress-test.md) rejected defining the success domain as lookup/readdir object selection and then claiming selected workloads fit. The repair began with upstream state transitions, classified their required effects, and retained out-of-model behavior as exclusions. The second wording review accepted the framing but explicitly left source classification, equal-oracle baselines and KVM evidence unfinished. This was a documented evaluation-design correction, with no new execution or raw performance result.

## Root cause

The report identifies a circular success criterion: selection by mechanism expressibility preceded independent workload requirements. Inference: omitted effects could disappear from both the test and its claimed coverage.

## Options and trade-offs

An explicitly narrow class can support useful scoped results with modest implementation effort, provided external requirements determine its membership and exclusions remain visible. Choosing only friendly examples is cheaper but establishes little coverage. Compiling the complete source closure costs substantially more and preserves Linux behavior beyond the selected examples. Stock acceptance establishes the admitted program’s safety properties, not completeness of its workload selection. Independent native Linux outcomes and separate cost comparisons fit today’s design; the historical narrowness supplied no measured performance advantage.

## Decision and rule location

The old pathname-only route is retired. [Design P2/P4 and Measurement](../../docs/design.md) owns complete source behavior, closure counts and the independent native oracle; [AGENTS.md Execution evidence](../../AGENTS.md) owns honest bounded claims. General closure-complete behavior remains open.

## Notice it early

Write the externally required operations and effects before selecting fixtures. Keep every excluded transition visible, and test whether the criterion would count a missing source effect as a success.
