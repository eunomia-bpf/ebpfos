# Individually valid reads admitted an impossible combined history

Checking each concurrent read against some overlapping publication is weaker than checking that all reads and updates fit one legal sequential history. Separate successful checks can contradict one another.

## What happened

The July 30 [target-lifetime plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq3-concurrent-target-lifetime-plan-review.md) rejected the original independent-read oracle and required one global history preserving writer order, completed-before order and the registry state machine. Negative controls included a locally overlap-valid but globally impossible history. The July 31 [implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-concurrent-target-lifetime-implementation-review.md) records a checker cross-check against exhaustive search for 12,100 frozen two-update/two-reader histories. These are host checker diagnostics, not a universal linearizability proof or a new KVM run.

## Root cause

The oracle existentially selected a different ordering for each read instead of finding a common ordering for the complete captured history; the plan review states the defect.

## Options and trade-offs

Independent read checks are cheap and useful for object identity but cannot establish a combined history. A bounded global checker adds search and event-capture effort and can falsify an impossible history; it still covers only captured operations. A full proof needs the actual Linux concurrency model and implementation invariants. Stock admission establishes separate access-safety properties, and instrumented checker cost is not runtime performance.

## Decision and rule location

The historical checker was repaired; the selected-target mechanism was retired. [Design P4/P5 and Measurement](../../docs/design.md) owns faithful effects and switching obligations; [AGENTS.md Execution evidence](../../AGENTS.md) forbids converting bounded checks into proofs. Complete compiled switching remains open.

## Notice it early

Include two reads whose individually permissible values cannot share a total order. Require one witness order for all captured operations and preserve invocation, response and writer ordering.
