# An explicit zero precheck shrank only the inequality loop

Equivalent source checks need not have equal code-generation effects. An
explicit empty-loop check improved the inequality fixture while equality
already compiled to the same bytes. Assuming equivalent forms converge, or
equal verifier state counts mean equal work, would misread this result.

## What happened

On 2026-10-10, [a6273a78](https://github.com/eunomia-bpf/ebpfos/commit/a6273a78)
published the control and extracts.
The [PX2 zero-precheck prototype](../../experiments/proto/bpf-loop-zero-precheck/README.md)
asks whether handling an empty length before the loop makes equality and
inequality exits compile alike. Both entries capture `records = data.records
& 255`, then execute `if (!records) { data.result = 0; return 0; }` before
a constant-bounded 256-iteration loop. The only pair difference is
`if (i >= records) break` versus `if (i == records) break`. Captured length
is unchanged in the body; the index advances by one without skipping the
exit. Those facts justify equivalence in this fixture, not an arbitrary
Linux predicate replacement.

Ordinary Clang 18.1.3/LLVM 18 BPF v3 still emits different loop shapes:
inequality counts up with a less-than backedge, equality counts down with
a nonzero backedge test. Both retain the zero-entry check and the same eight
calls in the same order. This control uses only an unhinted target-0 guard
and inline eight-step recurrence bodies with volatile stores; body IR
compiles once. Shared bodies and probability hints are outside its scope.

One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. Both
stock loads admit; 2,048 BPF and 2,048 separately run native C checks match
1,024 independent single-step oracle cases. Every length 0–255 is checked
for counts 0/112 and dominant targets 0/7. Eight BPF and eight native empty checks retain zero sum, all-ones observed and unchanged inputs and
length. These final snapshots do not prove every store, fault, concurrent
observation or kernel-function behavior. No timings or budget changes.

| Entry | ELF / loaded entry slots | Complete loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states |
|---|---:|---:|---:|---:|
| `>=` | 50 / 50 | 642 / 3,804 | 260 | 39,641 / 2,410 / 238 |
| `==` | 47 / 47 | 639 / 3,788 | 244 | 39,638 / 2,410 / 238 |

Equality saves three loaded BPF slots, 16 JIT bytes and three processed
instructions. Maximum states per instruction remain 37; total and peak
states match. Each JIT entry has ten conditionals, eight calls and
pushes/pops/leave 5/4/1. All ten LLVM-reported BPF stack frames remain zero.
None reaches the unchanged 1,000,000 processed-instruction limit. Equal
state counts do not establish equal code size or processed work; these
counters do not measure verifier time, memory consumption or runtime speed.

Postprocessing compares the saved compiler output and stock counters with
[the prior implicit-zero fixture](px2-empty-loop-exit-code-shapes.md), not a
new baseline guest. Inputs, permutations and all oracle values match.
Equality's unlinked bytes and relocations are identical and its loaded
sizes/counters remain unchanged. The inequality entry loses its extra
constant-valued setup branch and duplicate mask: 54→50 ELF slots,
645→642 complete loaded slots, 272→260 entry JIT bytes, 39,656→39,641
processed instructions and 2,411→2,410 total states. Peak remains 238.
The precheck therefore narrows the gap without merging the predicates.
Neither JIT byte equality nor a runtime benefit is claimed from this
cross-run comparison.

An equivalent early source check can affect ordinary compilation
asymmetrically, as the following source-based explanation records.

## Root cause

The early source check affects ordinary compilation
asymmetrically; equality absorbed it, inequality improved but retained its
different induction variable. It is a measured compiler fact, not a new
product lowering rule or WK gain. A direct captured-length loop bound is
still a follow-up. [AGENTS.md](../../AGENTS.md) and
[design P3/P4/P6](../design.md) own the current requirements.

## Options and trade-offs

Retaining the source form costs no new analysis and preserves Linux effects,
but requires measuring the emitted shape. Moving this zero check outside
the loop preserves the fixture's captured-length/unit-stride conditions and
reduces inequality's text and proof work; it does not merge the predicates
or establish speed. A generic rewrite needs actual value/mutation and exit
proofs for each source idiom, at more analysis/exclusion effort. Equality
saves three slots and 16 JIT bytes here while total/peak states stay equal.
All choices must preserve source effects and stock checks under
[Design P3/P4/P6](../design.md); no product rule or whole-image gain was tested.

## Decision and rule location

Retain a scoped measurement and identify the prior baseline as saved output,
not a rerun. The primary analysis owns its source-equivalence conditions;
[Design Measurement](../design.md) and [AGENTS.md](../../AGENTS.md) own current
admission/execution claims. No general precheck lowering landed.

The prototype analysis cites raw `results/proto-bpf-loop-zero-precheck-20261010/`
and the previously published `results/proto-bpf-loop-empty-exit-20261010/`.
Current raw retains compressed KVM output, verifier logs, source snapshots,
compiler output and public code dumps. Its adjacent 17 CSVs total 176,324
bytes, including two prior-run comparison rows and every bounded match.
Seven executed sources plus the postprocessing source match their snapshots.

## Notice it early

Compare predicates with identical length, inputs, permutations and captured
values. Verify byte/relocation equality separately from loaded sizes,
processed work and states. Name any saved-output baseline; these counters
cannot supply verifier time, memory consumption or execution speed.

## Related lessons

- [Implicit zero check](px2-empty-loop-exit-code-shapes.md).
- [Captured bound](px2-captured-bound-matches-inequality.md).
- [Processed work versus states](px2-loop-exit-proof-work-versus-states.md).
- [Performance attribution](performance-attribution.md).
