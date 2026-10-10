# The benchmark label did not identify the actual operation

A paper description or workload name can differ from the pinned benchmark’s source operation. Labeling a stat loop as open/close changes what the resulting rate can establish.

## What happened

The July 26 [FxMark plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-rq2-fxmark-experiment-plan.md) traced the official source and found the selected metadata path measured stat despite published open/close wording. It used the actual source operations and tree construction in the experiment rather than the informal label. Later [readdir result scope](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-rq2-fxmark-readdir-formal-v1-result-review.md) separately retained enumeration and shared-directory contention, without treating them as a universal lookup or BPF-invocation cost.

## Root cause

The proposed interpretation inherited shorthand instead of tracing the selected source path and counted work.

## Options and trade-offs

Use the pinned source operation and its count, with source-reading effort but no semantic changes. Another benchmark can test open/close when that is the actual question. Renaming results to the paper label is cheap but misstates Linux work; patching the benchmark requires an adapted label and new evidence. Stock admission and runtime speed depend on actual executed code. Today’s compiler/native comparisons must preserve the same operation and count rather than infer them from a name.

## Decision and rule location

The historical plan used source-grounded operation definitions. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own the subject actually measured.

## Notice it early

Trace the benchmark entry to its system calls, count successful work and inspect tree preparation before interpreting a rate or reproducing paper terminology.
