# A concurrent probe shared progress and lost observations

A four-CPU test can corrupt its own loop progress or observation counters even when its compiler transformation is the intended subject. A broken fixture cannot distinguish source semantics from test interference.

## What happened

The [2026-10-05 C++ loop report](../history/toolchain-before-end-state/p-loop-native-entries/CPP.md) records a memory-only KVM fixture incorrectly sharing one progress counter across CPUs. Binding a per-CPU map value before calling the root let same-CPU resume recover the same object. The [multi-block loop report](../history/toolchain-before-end-state/p-loop-native-entries/CFG.md) separately records a non-atomic completion counter losing increments across CPUs; an atomic observation counter repaired that fixture. Failed runs remain under `results/p-loop-cpp-20261005/` and `results/p-loop-cfg-20261005/`. Corrected tests checked one prelude/completion per logical invocation, including 183 entries for 61 stepped calls. These are diagnostic fixtures, not whole-source ownership or BusyBox admission gains.

## Root cause

The reports identify test-owned shared mutable state without the intended per-invocation isolation or atomic accounting. Inference: multi-CPU execution exposed an assumption that sequential host comparisons did not exercise.

## Options and trade-offs

Single-CPU testing is simple but hides cross-CPU interference. Per-invocation or justified per-CPU fixture state gives repeatable observations at setup cost, but per-CPU storage is only correct when migration and nested users are accounted for. Atomic observation counters preserve counts with measurement overhead; they must not silently strengthen original Linux operations. Separate source state from diagnostic counters and preserve the source's synchronization. Today's compiled runtime must also preserve CPU/context and continuation identity; these fixed fixtures prove only their bounded cases under stock admission.

## Decision and rule location

[Design Execution, P4 and P7](../../docs/design.md) own source context and effect fidelity. [AGENTS.md Execution evidence](../../AGENTS.md) requires honest KVM observations. This lesson adds no runtime gate or blanket per-CPU representation rule.

## Notice it early

Run multiple simultaneous callers and nested/re-entered calls. Check progress storage identity, operation counts and full output independently, and retain failed fixture evidence when correcting the oracle.
