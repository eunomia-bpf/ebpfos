# A loop cut did not establish transport of its live resources

A continuation boundary must preserve every live reference, mapping, early exit and ordered effect. Pure address arithmetic from an opaque parameter does not prove that the crossing value belongs to an admitted object.

## What happened

On 2026-09-22 [commit 819ddab5](https://github.com/eunomia-bpf/ebpfos/commit/819ddab5) located copy_strings’ 131,072-bound page-copy loop against an 8,192 jump-sequence budget. [commit 81df0a06](https://github.com/eunomia-bpf/ebpfos/commit/81df0a06) withdrew direct decomposition because it carried a live page, task-local mapping, release ordering and eight early exits. [commit b26bc7a4](https://github.com/eunomia-bpf/ebpfos/commit/b26bc7a4) then found 211 alleged arena-relative cuts: 175 lacked any admitted parameter and 13 became fabricated transport candidates. Its object-specific base/induction proof removed the unsupported classification. Those commits record analysis and refusal, not implemented resumable copy_strings.

The whole goal document specifies why the September 22 remedy was withdrawn before implementation: `BOUNDED_LOOP_PROJECTION_KEYS` credited a component name, so adding `copy_strings` would have hidden both backedges without proving either iteration shape. The retained obligations were unit/source PCs 127/111889 and 162/111924. The source bound was 131,072 bytes; the observed standalone load processed 507,983 instructions and stopped at an 8,193-jump sequence against the pinned 8,192 limit. The authentication-only pass retained both obligations, made no IR rewrite and produced no transport candidate for the unresolved page/local mapping. These are historical modified-route diagnostics, not a new stock run or execution of resumable copying. [Whole September goal document retained until October 1](https://github.com/eunomia-bpf/ebpfos/blob/81df0a06995bb34b5911fdc3dec1e737acc93308/docs/research/whole-os-goal.md#continuation-boundary-authentication-2026-09-22).

## Root cause

The classification treated derivation from any function parameter as derivation from a specific valid arena object, and a component-level loop label could hide distinct backedges.

## Options and trade-offs

A trip cap reduces proof work but truncates valid argument copying. Saving raw scalar cursors is cheap but loses reference and mapping authority. Faithful compiled steps need actual typed objects, retained scopes and every exit/effect, at substantial compiler/runtime effort and re-entry cost. Stock limits remain unchanged; admission or metadata alone proves no Linux continuity.

A component-wide label is inexpensive but can silently credit unrelated loops. Tracking the actual header, latch, recurrence, exits and ordered releases adds analysis effort and keeps each still-present backedge visible. A source numeric bound also does not guarantee practical admission within the unchanged verifier's analysis limits. Removing a required dependency from a diagnostic unit changes its scope; it cannot close the product's actual call graph. The record measured analysis work only, with no runtime-speed result. [Whole September goal document retained until October 1](https://github.com/eunomia-bpf/ebpfos/blob/81df0a06995bb34b5911fdc3dec1e737acc93308/docs/research/whole-os-goal.md#continuation-boundary-authentication-2026-09-22).

## Decision and rule location

[AGENTS.md](../../AGENTS.md) prohibits private verifier/execution engines and structure-hiding repairs. [Design P2–P4](../design.md) requires complete, faithful compiled dependencies under stock verification; general compilation remains open.

## Notice it early

Enumerate all live values, early exits and release ordering at the proposed cut. Require an actual object/lifetime basis for each crossing and compare full copied arguments beyond one quantum.

Use a function containing two different loops as a control: proving one shape must not discharge the other. Retain both source and emitted backedge locations, and check whether the emitted loop still exists after the proposed change. [Whole September goal document retained until October 1](https://github.com/eunomia-bpf/ebpfos/blob/81df0a06995bb34b5911fdc3dec1e737acc93308/docs/research/whole-os-goal.md#continuation-boundary-authentication-2026-09-22).
