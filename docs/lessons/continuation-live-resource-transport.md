# A loop cut did not establish transport of its live resources

A continuation boundary must preserve every live reference, mapping, early exit and ordered effect. Pure address arithmetic from an opaque parameter does not prove that the crossing value belongs to an admitted object.

## What happened

On 2026-09-22 [commit 819ddab5](https://github.com/eunomia-bpf/ebpfos/commit/819ddab5) located copy_strings’ 131,072-bound page-copy loop against an 8,192 jump-sequence budget. [commit 81df0a06](https://github.com/eunomia-bpf/ebpfos/commit/81df0a06) withdrew direct decomposition because it carried a live page, task-local mapping, release ordering and eight early exits. [commit b26bc7a4](https://github.com/eunomia-bpf/ebpfos/commit/b26bc7a4) then found 211 alleged arena-relative cuts: 175 lacked any admitted parameter and 13 became fabricated transport candidates. Its object-specific base/induction proof removed the unsupported classification. Those commits record analysis and refusal, not implemented resumable copy_strings.

## Root cause

The classification treated derivation from any function parameter as derivation from a specific valid arena object, and a component-level loop label could hide distinct backedges.

## Options and trade-offs

A trip cap reduces proof work but truncates valid argument copying. Saving raw scalar cursors is cheap but loses reference and mapping authority. Faithful compiled steps need actual typed objects, retained scopes and every exit/effect, at substantial compiler/runtime effort and re-entry cost. Stock limits remain unchanged; admission or metadata alone proves no Linux continuity.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) prohibits private verifier/execution engines and structure-hiding repairs. [Design P2–P4](../design.md) requires complete, faithful compiled dependencies under stock verification; general compilation remains open.

## Notice it early

Enumerate all live values, early exits and release ordering at the proposed cut. Require an actual object/lifetime basis for each crossing and compare full copied arguments beyond one quantum.
