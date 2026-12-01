# A captured loop bound compiled to the prechecked inequality exit

Different optimized IR can converge to identical unlinked BPF bytes before
stock checking. Equivalent source loops and equal retained state counts can
still differ in text and processed work. The actual compilation stage and
loop conditions determine what can be compared.

## What happened

On 2026-10-10, [3aa89aa4](https://github.com/eunomia-bpf/ebpfos/commit/3aa89aa4)
published the same-run comparison and extracts.
The [PX2 captured-bound prototype](../../experiments/proto/archive/loops/bpf-loop-captured-bound/analysis.md)
compared three ordinary C forms in one stock KVM run. Each captures
`records = data.records & 255` and returns zero for an empty length before
the loop. Two use a constant 256-iteration bound with `i >= records` or
`i == records` exits; the third directly uses `i < records` as its bound.
The captured length cannot change and the index advances by one. Those
facts make these fixture operations equivalent, not arbitrary Linux loops.

Clang 18.1.3/LLVM 18 BPF v3 emits identical unlinked bytes and relocation
records for the captured bound and inequality exit. They use an incrementing
index and less-than backedge. Equality instead becomes a countdown with a
nonzero backedge test. All retain the zero-entry check and the same eight
calls in the same order. The optimized inequality IR has four conditional
branches, while direct bound and equality have three; the extra branch is
absent after ordinary code generation. An IR branch count did not establish
a bytecode difference.

Only unhinted target-0 guard dispatch and inline eight-step recurrence
bodies with volatile writes are studied; body IR compiles once. Shared
bodies, probability hints and runtime timings are outside this question.
One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. All three
stock loads admit; 3,072 BPF and 3,072 separately run native C checks match
1,024 independent single-step oracle cases. Every length 0–255 is checked
for counts 0/112 and dominant targets 0/7. Twelve empty checks in each
group retain zero sum, all-ones observed and unchanged inputs/length.
These bounded final snapshots do not prove every store, fault, concurrent
observation or Linux-function behavior. No verifier budget changes.

| Form | ELF / loaded entry slots | Complete loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states |
|---|---:|---:|---:|---:|
| Inequality exit | 50 / 50 | 642 / 3,804 | 260 | 39,641 / 2,410 / 238 |
| Equality exit | 47 / 47 | 639 / 3,788 | 244 | 39,638 / 2,410 / 238 |
| Captured bound | 50 / 50 | 642 / 3,804 | 260 | 39,641 / 2,410 / 238 |

Equality saves three loaded slots, 16 JIT bytes and three processed
instructions. Maximum states per instruction remain 37 in all forms;
total and peak states match. Each JIT entry has ten conditionals, eight
calls and pushes/pops/leave 5/4/1. All 11 LLVM-reported BPF stack frames
remain zero bytes. Native entries are each 246 bytes with eight calls and
ten conditionals. No load reaches the unchanged 1,000,000 processed limit.
Unlinked byte equality does not assert equality of loaded map IDs/addresses
or JIT bytes; these counters do not measure verifier time, memory use or
execution speed.

## Root cause

The direct bound converges with the prechecked inequality exit, while
equality keeps a different induction variable. Different optimized IR can
converge before stock verification, and equal state counts need not imply
equal text or processed work. This extends the
[explicit-zero measurement](px2-explicit-zero-loop-precheck.md); it is a
compiler fact, not a generic lowering rule or WK admission gain.
[CONTRIBUTING.md](../../CONTRIBUTING.md) and [design P3/P4/P6](../../docs/design.md) own the
current requirements.

## Options and trade-offs

Keeping the actual source loop and normal code generation costs little new
effort and preserves its effects. A captured direct bound is simpler source
here, but produces inequality's same bytes rather than a measured speedup.
Equality saves three slots, 16 JIT bytes and three processed instructions;
selecting it generically needs proofs of unchanged length, unit stride and
reachable exits. That costs compiler analysis and excludes different
recurrences. Neither byte convergence nor a smaller fixture proves Linux
function equivalence or whole-image gain. [Design P3/P4/P6](../../docs/design.md)
requires source behavior and stock checks intact; no timing was measured.

## Decision and rule location

Keep identical unlinked bytes distinct from loaded map identities and JIT
size counters. The primary analysis owns the bounded conditions;
[Design Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own
execution and stock claims. No product loop rewrite or WK gain followed.

The prototype analysis cites raw `results/proto-bpf-loop-captured-bound-20261010/`,
retaining compressed KVM output, verifier logs, compiler IR, source
snapshots and public code dumps. Its adjacent 16 CSVs total 235,822 bytes,
including all verdicts, three pair comparisons and every bounded match
and input order. The seven executed sources match the published snapshots.

## Notice it early

Use the same run and inputs for source-form comparisons. Inspect optimized
IR, unlinked bytes/relocations, loaded function lengths and JIT separately.
Before changing stride or allowing body mutation, restate equivalence
rather than inheriting this unit-stride result.
The [CRC call fixture/CSV](../experiments/eval/git-crc-calls-20261020/analysis.md)
repeats the captured-input issue: reloading request count/length after an opaque
export call leaves both 64/1,024-call drivers at 1,000,001 processed instructions.
Capturing both once admits the intended fixed 1,024-call window; this repairs
only the measurement driver, keeps CRC body bytes and budgets unchanged, and
does not isolate which captured field accounts for the admission change.

## Related lessons

- [Explicit zero precheck](px2-explicit-zero-loop-precheck.md).
- [Equality exit](px2-loop-equality-removes-constant-bound.md).
- [Empty-loop code shapes](px2-empty-loop-exit-code-shapes.md).
- [Processed work versus states](px2-loop-exit-proof-work-versus-states.md).
