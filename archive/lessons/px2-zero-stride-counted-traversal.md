# A visit counter admitted zero-stride traversal; index forms changed proof work

Data-cursor progress and loop termination are separate facts when the source already bounds visits. A zero stride can be valid, while replacing a cursor with ordinal indexing can save a spill yet increase stock proof work. The [paired control](../../experiments/proto/archive/loops/bpf-loop-zero-stride/analysis.md) prevents either property from being inferred from cursor movement or code size alone.

## What happened

On 2026-10-10, [61079cb3](https://github.com/eunomia-bpf/ebpfos/commit/61079cb3054145d2634bc7aad70f2a75956fc6be) published the following counted traversal.

The [PX2 zero-stride prototype](../../experiments/proto/archive/loops/bpf-loop-zero-stride/analysis.md)
captures `records = data.records & 255` as a visit count and
`stride = data.stride & 1`. One counted loop increments a separate array
cursor; another computes `step * stride`. A zero stride repeats record zero
for the requested number of visits. The counter still advances by one, and
neither counter nor index can wrap in this range. This is an originally
counted source operation, not a cap added to an unbounded Linux traversal.

Clang 18.1.3/LLVM 18 BPF v3 turns the cursor into a pointer incremented by zero
or 24 bytes, with the increment spilled to eight stack bytes and a separate
32-bit iteration counter. The ordinal multiplication becomes a select
between zero and a 64-bit iteration counter, followed by a multiply-by-24
address calculation. Its BPF/JIT select adds one conditional. Both optimized
IR entries have one switch and three conditional branches; both ELF entries
occupy 55 slots with 52 instructions and eight calls in the same order.
Their unlinked bytes and relocation records differ despite equal sizes.

One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. Both stock
loads admit. All 4,096 BPF and 4,096 separately run native C checks match
2,048 single-step recurrence oracle cases: every visit count 0–255 and stride
0/1, recurrence counts 0/112 and dominant targets 0/7. Each build includes
2,048 zero-stride checks, including 2,040 positive visit counts. Zero-stride
results also satisfy the one-visit sum times visit count modulo 64 bits and
the same final observed value. Inputs, count and stride stay unchanged;
16 empty checks per build retain zero sum and all-ones observed. Bounded
snapshots do not prove every store, fault, concurrency or Linux behavior.

| Form | Loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states | Maximum states per instruction | Entry stack bytes |
|---|---:|---:|---:|---:|---:|
| Incremented cursor | 647 / 3,843 | 299 | 41,603 / 2,411 / 234 | 37 | 8 |
| Iteration times stride | 647 / 3,837 | 293 | 61,043 / 4,615 / 276 | 24 | 0 |

Ordinal indexing saves six JIT bytes and the spill, but processes 19,440 more
instructions and explores 2,204 more total states, with peak states up by 42.
Maximum states per instruction falls by 13. Neither reaches the unchanged
1,000,000 processed limit. JIT conditionals are ten versus 11; pushes/pops/leave
stay 5/4/1. All eight body stack frames are zero. Native entries are 260 versus
279 bytes, each with eight calls and ten conditionals. No timing is measured.

## Root cause

The stock verifier can establish termination independently of data-index
progress for this counted traversal. Saving a stack spill and JIT bytes
does not establish less proof work, and equal BPF slot counts do not establish
equal verification cost. Aggregate counters do not identify an individual
pruning cause. This is no generic Linux lowering, speed result or WK gain;
the visit-count and stride semantics differ from the preceding prototype.
No kernel, budget or bytecode rewrite is involved. [CONTRIBUTING.md](../../CONTRIBUTING.md)
and [design P3/P4/P6](../../docs/design.md) own current requirements.

The analysis cites raw `results/proto-bpf-loop-zero-stride-20261010/`, retaining
compressed KVM output, stock verifier logs, compiler IR, executed sources,
public code dumps and a generated-work archive. Its adjacent 16 CSVs total
396,540 bytes, including verdicts, pair differences and every bounded
match/input/order. All seven executed sources match the published snapshots.

## Options and trade-offs

- **Retain the incremented cursor and independent source visit counter:** this stock-admitted form preserves repeated record-zero visits. It uses an eight-byte spill and six more JIT bytes, but processes 19,440 fewer instructions and retains 2,204 fewer total states in this pair. [Proof delta](../../experiments/proto/archive/loops/bpf-loop-zero-stride/proof-delta.csv).
- **Compute the index from the ordinal:** preserves the bounded source order and removes the spill; the extra select changes proof exploration. Equal slot counts and a smaller JIT do not establish lower verifier time or faster execution. Generic selection would need compiler effort plus the missing measurements; [the README](../../experiments/proto/archive/loops/bpf-loop-zero-stride/analysis.md) records no timing.
- **Reject zero stride or stop when the cursor does not advance:** would lose valid repeated visits and their volatile effects. Adding an unrelated count cap likewise changes the source contract; [design P3/P4](../../docs/design.md#required-properties) requires using the source's existing bound rather than truncating work.

## Decision and rule location

No generic Linux lowering was selected. The [prototype](../../experiments/proto/archive/loops/bpf-loop-zero-stride/analysis.md) establishes the finite count/stride case; [design.md](../../docs/design.md#measurement-and-testing), [implementation.md](../history/2026-10-25-implementation-before-organization.md#current-phase-whole-image-batch-failures-fixed-by-cluster) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own fidelity, whole-image attribution and the current verifier rules.

## Notice it early

Identify the actual source termination variable before normalizing the data address. Check zero stride with positive counts and preserve both recurrence sum and final observation; retain spills, code and state counters before deciding which form is cheaper. These proposed checks follow the [executed matrix](../../experiments/proto/archive/loops/bpf-loop-zero-stride/analysis.md), whose snapshots do not prove every intermediate store.

## Related lessons

[Positive stride specialization](px2-runtime-stride-versus-specialized-loops.md), [counted backward movement](px2-bidirectional-counted-cursor.md), [external progress counters](loop-progress-in-external-storage.md), and [bounded source work](loop-caps-short-io.md).
