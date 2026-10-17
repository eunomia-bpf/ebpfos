# The exit predicate changed LLVM's loop simplification

Source-equivalent loop predicates can optimize to different code and change stock proof work. Equality is justified here by the fixture's captured nonzero length and unit stride; that does not authorize replacing arbitrary Linux comparisons. [Source argument](../../experiments/proto/archive/loops/bpf-loop-exit-equality/README.md).

## What happened

On 2026-10-10, [4ac0b7bb](https://github.com/eunomia-bpf/ebpfos/commit/4ac0b7bb) published the equality comparison and adjacent extracts.

The [PX2 loop-exit equality prototype](../../experiments/proto/archive/loops/bpf-loop-exit-equality/README.md)
compared two ordinary C loops, both with a constant 256-iteration bound:
`if (i >= records) break` and `if (i == records) break`. The captured length
is `(records_minus_one & 255) + 1`; the index starts at zero, advances by one
and cannot skip that length. The body cannot change the captured length.
These fixture facts make the source operations equivalent. They do not
justify replacing arbitrary Linux loop predicates.

Ordinary Clang 18.1.3/LLVM 18 BPF v3 leaves the inequality form with two
loop comparisons, against 255 and the captured masked length minus one.
The equality form simplifies to one backedge comparison against the latter
value: the constant-bound comparison disappears. The archived optimized IR
shows this directly. Both forms retain one switch and all eight target
calls; only the probability-hinted guard retains branch weights. Call order
and relocation positions also change. This is ordinary compiler output;
no bytecode was rewritten to alter what the verifier sees.

Twelve programs cover both predicates, tree/unhinted target-0 guard/hinted
guard dispatch (probability 0.890625), and inline/shared eight-step bodies
with volatile writes. Body IR compiles once per style. One one-vCPU KVM
guest booted unchanged canonical Linux 7.1.8 #10. All 12 stock loads admitted;
12,288 BPF and 2,048 separately run native C checks matched 1,024 independent
single-step oracle cases. Every requested length 1–256 was checked for
counts 0/112 and dominant targets 0/7. Checks cover sum, final observed value
and unchanged inputs/length; they do not prove every store, fault,
concurrent observation or arbitrary kernel behavior. No timing was measured.

Every equality pair saves four BPF instruction slots and 32 JIT bytes.
Entry code changes 51→47 ELF slots, ten→nine conditional branches and
274→242 JIT bytes. Complete inline programs change 643→639 slots and
3,818→3,786 JIT bytes; shared programs change 487→483 slots and
2,781→2,749 bytes. The equality entry preserves one fewer machine register;
pushes/pops/leave are 4/3/1 versus 5/4/1. All 29 LLVM-reported BPF stack
frames remain zero bytes, a separate measurement from register saves.

| Style / dispatch | Processed `>=`→`==` | Total states `>=`→`==` | Peak states `>=`→`==` |
|---|---:|---:|---:|
| Inline / tree or guard | 34,891→35,511 | 2,434→2,197 | 215→156 |
| Inline / hint | 52,142→52,084 | 2,248→2,247 | 244→242 |
| Shared / tree or guard | 32,230→32,850 | 2,437→2,201 | 218→157 |
| Shared / hint | 49,481→49,423 | 2,251→2,250 | 244→242 |

Smaller equality code processes 620 more instructions in unhinted entries,
while maximum states per instruction fall 29→26 and total/peak states also
fall. Hinted entries instead process 58 fewer; maximum remains 31, total
falls by one and peak by two. The processed-instruction limit remains
1,000,000; none of these loads reaches it. These metrics do not establish
verifier time or memory consumption. The specific pruning cause was not
isolated.

## Root cause

The exact source predicate matters to compiler loop simplification. In this
fixture equality recovers the single-comparison loop and the code/state
counts previously observed with a runtime loop bound. The result extends
[the extra-bound measurement](px2-loop-exit-proof-work-versus-states.md),
without establishing a general compiler lowering rule or WK admission gain.
Lengths that can be zero are still an open follow-up: the first body must
then be guarded.

The prototype's analysis cites raw
`results/proto-bpf-loop-exit-equality-20261010/`, retaining compressed KVM
output, verifier logs, compiler IR and public code dumps. Its adjacent 16
CSVs total 510,305 bytes and retain all verdicts, six differences, every
bounded match and input order. Sources match the executed snapshots.
## Options and trade-offs

Keeping `>=` retains an explicit constant-bound test and larger code, but processes less work for unhinted dispatch here. Equality saves a branch and register while increasing unhinted processed work; the fixture proves equivalence only because the index cannot skip the captured positive length. A generic predicate rewrite would need stronger range, stride, overflow and mutation analysis, with more compiler effort and a separate source argument. Ordinary optimization respects those obligations without bytecode rewriting. No timings or WK gain were measured, so smaller code is no demonstrated performance win. [IR, counter and semantic comparison](../../experiments/proto/archive/loops/bpf-loop-exit-equality/README.md).

## Decision and rule location

No product predicate rewrite was selected. Requirements remain in [AGENTS.md](../../AGENTS.md) and [design P3/P4/P6](../design.md); unchanged stock limits and faithful source behavior remain mandatory.

## Notice it early

Inspect whether ordinary optimization keeps the extra comparison before attributing verifier changes to a source bound. Establish start, stride, captured length and possible overflow; include a zero-length control before considering a wider rewrite. That zero-length case remains a proposed follow-up, not an executed result. [Measured scope and follow-up](../../experiments/proto/archive/loops/bpf-loop-exit-equality/README.md).

## Related lessons

[Extra bound and state counts](px2-loop-exit-proof-work-versus-states.md), [runtime-bound hint reversal](px2-runtime-bound-reversed-dispatch-proof-work.md), [loop scalar range](loop-scalar-range.md).
