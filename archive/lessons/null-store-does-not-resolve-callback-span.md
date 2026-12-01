# A NULL store did not identify the callback span it could overwrite

A known NULL producer supplies the stored value, not the extent and field
identity of its destination. Closing an indirect-call target set still needs
the actual object and complete written span; otherwise an unresolved sentinel
write could be excluded as data without establishing whether it reaches a
callback field. [Scoped source check](../archive/experiments/sc-static-calls/effect-prerequisites.md).

## What happened

On 2026-10-10, [609e1b7b](https://github.com/eunomia-bpf/ebpfos/commit/609e1b7b)
retained four C++ canonical-IR source verdicts. The
[four-row CSV](../archive/experiments/sc-static-calls/tracepoint-sentinels-20261010.csv)
records `tracepoint_add_func` instructions 123/193 and
`tracepoint_probe_unregister` instruction 195 with unresolved full spans.
Instruction 304 in the latter function resolves and is data-only. Every row
has zero newly admitted functions and `not_run` differential status.

The probe preserves actual allocator/select origins and retained native
views. Raw `results/sc-tracepoint-sentinels-20261010.tar.gz` retains the C++
probe, command, compiler, build and output logs. These are host source
diagnostics, not four executed stores, a new census or stock loads. The
instruction numbers precede WK's preparation edits. Product code and target
sets remain unchanged. [Analysis and scope](../archive/experiments/sc-static-calls/effect-prerequisites.md).

## Root cause

A later 2026-10-10 [5c5360bb](https://github.com/eunomia-bpf/ebpfos/commit/5c5360bb)
[allocated-tail source check](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md)
recovers one span from the allocator's `allocsize` contract, acyclic PHI path
facts and the native flexible element layout. The write remains assigned to
erased callback storage, rather than excluded as data. Two other sentinel
spans remain unresolved; WK admission and KVM differential results are pending.
This adds the missing destination facts; NULL itself supplies none of them.

The original source check lacked a complete destination span for
three selected sentinel writes. Recognizing their NULL values could not
recover missing object/field facts. This is a recorded unresolved prerequisite,
not evidence of a false admission or an observed overwritten callback.
The fourth already-resolved data write demonstrates why these cases must
remain distinct. [Actual verdicts](../archive/experiments/sc-static-calls/tracepoint-sentinels-20261010.csv).

## Options and trade-offs

- Exclude every NULL store from callback effects. This is inexpensive and
  can shrink apparent target obligations, but loses writes that can clear
  callable storage and cannot preserve Linux registration behavior.
- Preserve unknown-writer status where the destination span is unresolved.
  This keeps dispatch open with no new runtime overhead and no unsupported
  admission credit; it costs compiler progress until the source facts are
  recovered. This is the retained decision.
- Recover allocation origins, address arithmetic and complete field spans.
  This requires source/type analysis and may resolve some cases without
  changing bytes. It must cover actual write width, aliases and source
  bounds rather than grant authority from NULL. The later allocated-tail
  analysis recovers one callback-bearing span this way, with no measured
  admission or speed gain. Two selected sentinel spans remain unresolved.

Complete source-derived effects and closed verified target sets fit
[Design P2/P4/P5](../../docs/design.md). Neither ignoring writes nor runtime fallback
can replace the unchanged stock admission obligation.

## Decision and rule location

[Function-pointer calls](../history/idioms/function-pointer-calls.md) and the
[C++ analysis](../../tools/componentizer/static_calls/indirect_calls.h) own
target closure and source effects. [Design Components](../../docs/design.md) owns
publication of verified dispatch; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest
host-versus-KVM evidence. Two sentinel spans remain unresolved after the later
already data-only store gains no new credit.

## Notice it early

Inspect the destination's origin, offset and full write width separately
from the producer value. Keep unresolved, callback-bearing and proven
data-only spans distinct. Use original and prepared instruction coordinates
with their actual source views; an empty callback list on an unresolved
span cannot establish a closed target set.

## Related lessons

- [Array views versus actual allocation](array-member-bounds-versus-allocation.md).
- [Unavailable callee effects](unavailable-callee-effects-keep-bindings-open.md).
- [Callable-storage derived pointers](callable-storage-derived-pointers.md).
- [Instruction-coordinate domains](instruction-coordinate-domains.md).
- [Allocation capacity and flexible-tail spans](allocated-flexible-tail-write-span.md).
