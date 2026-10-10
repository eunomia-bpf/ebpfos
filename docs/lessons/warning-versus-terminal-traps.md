# The same UD2 assembly form represented warnings and terminal BUGs

Instruction spelling alone did not distinguish a recoverable Linux warning from a terminal BUG. Giving every shared trap form a noreturn or infinite-wait meaning changed source behavior and diagnostic effects.

## What happened

On 2026-10-02 [f28a2289](https://github.com/eunomia-bpf/ebpfos/commit/f28a2289) scanned all 139 available fixed-set closures. The same UD2 form served WARN and BUG, with `BUGFLAG_WARNING` supplied by callsite flags. The [historical report](https://github.com/eunomia-bpf/ebpfos/blob/f28a2289/experiments/p-planner/bug-flags/summary.md) records 150 recoverable trap calls, 13 terminal traps and nine warning-record constructions; sets overlap. It found that the existing native infinite-wait terminal effect was equivalent to neither source case. That diagnostic changed no bytecode/verifier behavior and ran no new KVM test; raw outputs were `results/p-kop-20261002/bug-flags/`.

[The archived closure frontier](../history/retired-experiments/p-planner/closure-frontier-round12/summary.md), moved on 2026-10-10, reiterates that warning sites resume and cannot share a noreturn proof. This lane did not rerun the old census.

## Root cause

Shared instruction form was treated as complete semantics while kernel exception metadata distinguished recovery, terminal behavior and record construction.

## Options and trade-offs

One terminal lowering is easy and may simplify verifier control flow, but destroys warning continuation and can replace a trap with an unrelated hang. Interpreting the configured section/callsite metadata costs compiler effort and preserves Linux recovery and diagnostics. Leaving unknown forms unresolved is honest until a source-faithful lowering exists. P1/P3/P4 require per-instruction contracts and unchanged admission; prevalence counts do not predict gain when earlier blockers remain, and no runtime cost was measured.

## Decision and rule location

[Design Compilation/P1/P4](../design.md) owns kernel section conventions and source behavior; [AGENTS.md](../../AGENTS.md) excludes semantic shortcuts. Existing compiler metadata interpretation, not a new rule per function, is the required decision.

## Notice it early

Decode BUG table flags at each site and test both returning warning paths and actual terminal behavior before assigning noreturn.

## Related lessons

[exception table types](exception-table-types.md), [exact text assembly](exact-text-assembly.md), [zero gain probes](zero-gain-probes.md), [machine flags and atomicity](machine-flags-and-atomicity.md).
