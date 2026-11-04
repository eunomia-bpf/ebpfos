# A wide count preserved the guard relation and admitted two branching walks

Changing a bounded count's source type changed whether the emitted guard
constrained the loop operand. Keeping that relation improved two stock
loads, but a third still exhausted verification work. Source bounds and
affordable verification are separate obligations.

## What happened

On 2026-10-10, [commit `2552677c`](https://github.com/eunomia-bpf/ebpfos/commit/2552677cb5dfe4ed8596ba24bc77cd336f9492da)
published the following paired controls and retained their execution data.
The [PX2 captured count-width prototype](../../experiments/proto/archive/loops/bpf-loop-count-width/README.md)
compares `unsigned` and `unsigned long` captures at bounds 31/32/33.
Both capture `data.records & 255` once and return zero for zero or
above-bound counts. Otherwise they perform exactly the requested visits.
The mask makes source count values identical for every raw field value;
the separate unsigned visit counter cannot overflow in this range.
The paired source change is only the captured count's type. Shared
eight-target dispatch, recurrence bodies, volatile writes, inputs and
per-visit circular direction changes stay the same. This fixture contract
is not a guard or work cap proposed for Linux.

Ordinary Clang 18.1.3/LLVM 18 BPF v3 emits narrow entries of 544 bytes,
68 slots and 64 instructions. Wide entries have 536 bytes, 67 slots and
63 instructions. All have eight calls in the same order. Narrow-31 has
12 conditionals; the others have 11. All 14 LLVM-reported BPF frames are
zero. The wide capture changes generated register/control-flow choices:
its backedge compares `w8 < w7`, while narrow compares `r8 < r7`.
Widening the declaration does not mean every resulting operation is wider.
This pair does not isolate one instruction's effect on state pruning.

One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. All
three narrow loads reach the unchanged 1,000,000 processed-instruction
budget. Wide bounds 31 and 32 admit, processing respectively 976,420
and 924,191 instructions. Their total states are 30,512/29,518, peak
states 493/451 and maximum states per instruction 50/53. Each admitted
closure has 659 translated slots and 3,872 JIT bytes, with a 328-byte
entry. Wide bound 33 still fails at 1,000,001 processed instructions,
with 31,881 total states, 425 peak and maximum 61. Every failed load
returns `rc=-7`, `errno=7` (E2BIG), first reporting the processed-work
limit. Rejected counters are stopped observations, not completed costs;
rejected entries have no public loaded/JIT data or BPF execution.

## Root cause

Saved bytecode and rejection traces distinguish loss of a range fact
from unaffordable work after that fact is retained. Narrow entries guard
a separately masked 32-bit copy, then independently mask the original
`r7` for the loop. Logs retain `r7` maximum 255 and explore counters
beyond the source bound, as in the
[preceding control](../../experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/README.md).
Wide entries mask `r7` first and copy that scalar to `r1` for a 64-bit
subtract/unsigned-compare range test. The wide-33 trace shows both copies
with `id=1`, the subtraction with `id=1-34`, and the guard propagating
`r7` range 1–33. Its first loop branch retains maximum 33. Range retention
alone therefore does not establish affordable verification.

Wide-31/32 successful logs contain only final statistics, 178 bytes each;
their per-instruction range traces are unavailable. The wide-33 trace
supplies direct evidence of the relation propagation. Saved bytecode
shows the same wide guard structure with different constants for 31/32.
The post-run extractor distinguishes absent detailed trace from an
observed range or an unexplored-state claim; no KVM rerun or raised log
level is needed for the stated measurements.

The range-transfer account is directly observed in the rejected wide-33
trace. Applying it to wide-31/32 is an inference from their shared emitted
guard structure, not an observation of unavailable success-state traces.

## Options and trade-offs

Among wide entries, each adjacent pair differs in exactly two immediate
bytes, offsets 68/76, with identical 12 relocation records and static
layout. Bound 32 completes with 52,229 fewer processed instructions than
31, despite allowing more visits and having a larger maximum states per
instruction. Completed verification work therefore need not increase
with the allowed count, even in this small fixed-layout sequence. This does not explain a
particular pruning cause, prove a general cost law or establish 32 as
a global admission threshold; only these three bounds were measured.

Preserving the guarded scalar through lowering could improve stock range
reasoning without changing Linux's work or budget; general implementation
would need signedness, width and overflow proofs for each source operation.
This fixture's wider capture preserves its masked values, but blindly
widening Linux arithmetic could change overflow, layout or calling
conventions. Outlining or restructuring a loop could reduce verifier work
at a cost in calls, code size and compiler effort; neither was isolated
here. Capping requested work would change source behavior, and raising the
stock budget would violate the [design's verifier requirement](../../docs/design.md).
The measured one-instruction static saving establishes no runtime speedup.

## Decision and rule location

Treat source range preservation and stock admission cost separately under
[design P3/P4/P8](../../docs/design.md). These controls propose no general product
lowering. The [implementation plan](../../docs/implementation.md) still requires
actual closure-complete admission and execution before crediting progress.

All 1,040 admitted BPF checks and 3,168 separate native checks match an
independent single-step recurrence oracle. Every valid requested count
per variant runs with four command patterns, two recurrence counts and
two dominant targets. Actual inputs, permutations and command bytes are
retained. The 32 BPF and 96 native empty cases retain zero sum and the
all-ones observed sentinel. Snapshots check final result/observed and
unchanged inputs/count/commands, not every volatile store, fault or
concurrent mutation. Out-of-range behavior and cycles are not measured.
No product lowering or WK gain is claimed. A next control can vary the
guard's range-test form while retaining a wide captured count.

The README analyzes raw `results/proto-bpf-loop-count-width-20261010/`,
retaining 98 gzip files (4,337,385 bytes), including seven executed source
snapshots, KVM output, full stock logs, public code and generated work.
Its 19 adjacent CSVs total 421,149 bytes.
[admission.csv](../../experiments/proto/archive/loops/bpf-loop-count-width/admission.csv)
preserves all six verdicts and counters;
[count-ranges.csv](../../experiments/proto/archive/loops/bpf-loop-count-width/count-ranges.csv)
preserves actual state lines with explicit detailed-trace availability;
[wide-bytes.csv](../../experiments/proto/archive/loops/bpf-loop-count-width/wide-bytes.csv)
records the two-byte changes. The separate post-run inspection script
has a matching raw snapshot and supplies no execution claim.

## Notice it early

Compare the actual guarded value with the backedge operand in emitted
bytecode, then inspect scalar identities and ranges where detailed logs
exist. Keep missing traces explicit. Record both completed and stopped
work separately, and test source-equivalent pairs before generalizing a
type change or an apparent count threshold.

## Related lessons

- [A guard narrowed a temporary rather than the loop count](px2-guarded-count-range-lost-before-loop.md).
- [A branch walk retained a broad count](px2-branch-walk-count-range-budget.md).
- [Changing direction exhausted stock verification work](px2-changing-direction-hits-verifier-budget.md).
- [Narrow loop-counter arithmetic changed emitted proof structure](px2-loop-counter-width.md).

## Indexed source guard recurrence, 2026-10-14

The [55-row check/CSV](../../experiments/v-verifier/COMPOUND-BOUNDS-20261014.md) repeats this loss in `inat_get_avx_attribute`: source guards permit 32 rows/four columns, but independent W32/R64 masked copies leave a 1024-byte table indexed at 8160. Splitting Boolean guards and widening only IR both still reject. The existing predicate lowering now exposes one compiler-owned wide scalar cell for the dominating guard and original GEP; stock stack checks remain. A fresh unflagged extension avoids moving an original `nneg` promise onto rejected inputs. Final original-leaf KVM admits; the production-table differential matches 4,096 pairs. Host signed/unsigned, width, effect and earlier-extension controls pass. Raw failed/final IR, bytecode and logs: `results/v-compound-bounds-20261014/checks.tar.gz`; WK gain is pending.
