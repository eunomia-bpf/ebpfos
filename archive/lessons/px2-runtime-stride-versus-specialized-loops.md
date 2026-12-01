# A positive runtime stride admitted without selecting constant-stride loops

Specializing a captured positive stride can reduce processed verifier work while duplicating dispatch and increasing retained states. Admission, code size and proof cost therefore require separate comparisons; fewer processed instructions alone cannot select a faithful, efficient compiler form. The [paired prototype](../../experiments/proto/archive/loops/bpf-loop-runtime-stride/analysis.md) establishes this bounded case.

## What happened

On 2026-10-10, [387f257a](https://github.com/eunomia-bpf/ebpfos/commit/387f257a09621e95671875156d9ee60337f82532) published the following control.

The [PX2 runtime-stride prototype](../../experiments/proto/archive/loops/bpf-loop-runtime-stride/analysis.md)
captures a length masked to 0–255 and a stride masked to one or two before
traversing an array. It compares one variable-increment loop with source
that selects separate stride-1 and stride-2 loops. Captured values stay
unchanged, zero length returns early, and neither positive increment can
wrap in this range. Both source operations visit the same records.

Clang 18.1.3/LLVM 18 BPF v3 retains a 32-bit scalar index, variable increment
and masked index/multiply address calculation in the runtime form. Ordinary
code generation turns each constant-stride traversal into a 64-bit scalar
index plus a moving pointer advanced by 24 or 48 bytes. The separate loops
duplicate their eight-target dispatch: one versus two optimized IR switches,
eight versus 16 static direct call sites and ten versus 19 JIT conditionals.
Each execution path still calls once per visited record; both entries share
the same eight recurrence functions with volatile writes.

One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. Both stock
loads admit; all 4,096 BPF and 4,096 separately run native C checks match
2,048 independent single-step oracle cases. Every length 0–255 and both
strides are checked for recurrence counts 0/112 and dominant targets 0/7.
Sixteen empty checks in each group retain zero sum and all-ones observed.
Inputs, length and stride stay unchanged. These bounded final snapshots do
not prove every store, fault, concurrent observation or Linux-function behavior.

| Form | Loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states | Maximum states per instruction |
|---|---:|---:|---:|---:|
| Runtime stride | 647 / 3,839 | 295 | 50,813 / 2,152 / 203 | 36 |
| Separate constant strides | 682 / 3,984 | 440 | 50,333 / 3,386 / 315 | 33 |

Specialization costs 35 loaded slots and 145 JIT bytes. It processes 480
fewer instructions, while total states grow by 1,234 and peak states by 112.
Maximum states per instruction falls by three. Neither load reaches the
unchanged 1,000,000 processed limit. JIT pushes/pops/leave stay 5/4/1; all ten
LLVM-reported BPF stack frames are zero. Native entries are 260 versus 462
bytes. These are code/proof-work counts, not verifier time or execution speed.

## Root cause

The stock verifier handles this captured positive runtime stride without
specialization. Selecting constant strides changes address calculation and
duplicates dispatch, but improves only some verifier counters. Comparing
processed work alone would hide the larger explored-state population. This
does not establish a general kernel lowering or WK admission gain, and no
kernel, budget or bytecode rewrite is involved. The record helper changed
from the preceding prototype; cross-prototype counters cannot isolate stride
alone. [CONTRIBUTING.md](../../CONTRIBUTING.md) and [design P3/P4/P6](../../docs/design.md) own the
current requirements.

The analysis cites raw `results/proto-bpf-loop-runtime-stride-20261010/`,
retaining compressed KVM output, verifier logs, compiler IR, executed source
snapshots and public code dumps. Its adjacent 16 CSVs total 392,411 bytes,
including verdicts, pair differences and every bounded match/input/order.
All seven executed sources match the published snapshots.

## Options and trade-offs

- **One captured runtime-stride loop:** both source visits and bounded termination are retained; this stock-admitted fixture saves 35 slots, 145 JIT bytes and 1,234 total states versus splitting, while processing 480 more instructions. It is the simpler representation here, not a measured speed winner. [Paired code and proof data](../../experiments/proto/archive/loops/bpf-loop-runtime-stride/proof-delta.csv).
- **Separate constant-stride loops:** preserves this finite source operation and changes pointer arithmetic, but duplicates dispatch and increases peak states. Generic application to Linux would require actual invariant stride and source bounds; compiler effort and text growth must earn a measured benefit. The [README](../../experiments/proto/archive/loops/bpf-loop-runtime-stride/analysis.md) measures no timing or WK gain.
- **Add a cap or raise a verifier limit:** neither is tested or needed. A cap could truncate source work, and budget increases violate [CONTRIBUTING.md](../../CONTRIBUTING.md). Preserving captured source values and stock limits fits [design P3/P4/P6](../../docs/design.md#required-properties).

## Decision and rule location

This is a prototype observation, not a landed generic lowering. [Design compilation and measurement](../../docs/design.md#measurement-and-testing) require faithful compiler rules and WK attribution; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the unchanged-budget requirement. The paired [README](../../experiments/proto/archive/loops/bpf-loop-runtime-stride/analysis.md) remains the evidence owner.

## Notice it early

Before specializing a loop, retain the actual index and pointer forms, dispatch copies, all verifier counters and complete compared inputs. Treat timing as a separate experiment, and compare within the same prototype because its record helper changed. This proposed review method follows the [recorded scope](../../experiments/proto/archive/loops/bpf-loop-runtime-stride/analysis.md).

## Related lessons

[Captured bounds](px2-captured-bound-matches-inequality.md), [zero-stride visit counts](px2-zero-stride-counted-traversal.md), [processed work versus states](px2-loop-exit-proof-work-versus-states.md), and [loop caps](loop-caps-short-io.md).
