# Less total proof work did not mean fewer states per instruction

Grouping pure recurrence steps can reduce processed verifier work while increasing code size or a local state statistic. These quantities answer different questions and cannot be summarized as one uniform verification or execution improvement.

## What happened

On 2026-10-10 [137cc1bf](https://github.com/eunomia-bpf/ebpfos/commit/137cc1bf) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-quartets/analysis.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-quartets/results.csv), raw
`results/proto-loop-quartets-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The earlier [pairing control](px2-loop-pairing.md) grouped two steps of a
pure unsigned recurrence. This follow-up groups four, keeping a 32-bit
countdown and both public arguments at 64 bits. Source count is 0–63;
quartet groups are 0–15, followed by a two-step tail when bit 1 is set and
a single step when bit 0 is set. All eight caller-mask/linkage controls
loaded and matched 32,768 native cases. Each covers all four remainders,
including nonzero groups and zero counts. No source work is capped or omitted.

LLVM folds each quartet into one multiply/add with 64-bit constants,
while retaining the i32 countdown. Both main loops contain the same five
continuing BPF instructions, so fewer source iterations also mean fewer
iterations of this emitted body. Remainder handling nevertheless adds nine
callee slots: 19→28, program slots 81→90 and JIT bytes 408→448. Caller
bytes match across grouping before relocation; loaded callee bytes match
emitted and static/global callee pairs match. This comparison includes
arithmetic folding and remainder control flow, not only the group count.

Processed instructions fall 330→247 for ascending static callers,
322→212 for reversed masks and 259→176 for independently verified globals.
Ascending total/peak states fall 22/22→21/21, but maximum states per
instruction rises 5→7. Reversed statics instead fall 19/19→16/16 and
4→3; globals keep 11/11 while falling 3→2. No stock limit is reached.
The aggregate counters do not locate or explain individual pruning choices,
and smaller proof work or JIT size differences do not establish execution
speed. Cycles and verification time were not measured.

## Root cause

Four source steps fold into one arithmetic update, reducing iterations, while two remainder branches add code. In the ascending caller case, less aggregate processed work coexists with a larger maximum states-per-instruction value. Aggregate statistics do not establish the exact pruning decisions or identify which instruction accounts for that maximum.

## Options and trade-offs

The measured trade-off is lower processed work, larger remainder code
and context-dependent changes in state counts. Report these separately.
Grouping real Linux iterations additionally has to preserve intermediate
stores, faults, callbacks, exits and ordering; matching this final pure
scalar does not establish that argument. No product rule or WK admission
gain follows. [CONTRIBUTING.md](../../CONTRIBUTING.md) and
[design P2–P4 and Measurement](../../docs/design.md) own source preservation,
unchanged stock limits and evidence scope; LS owns the lesson index.

Grouping two steps has smaller remainder code and more iterations here; four steps reduce measured proof work but add nine slots and 40 JIT bytes. These observations cost controlled compilation/load comparisons and preserve this bounded pure scalar's semantics. Effectful Linux loops need a separate faithful-lowering argument, not an assumed gain from fewer iterations. Unchanged stock limits and ordinary arithmetic optimization fit P2–P4; no cycles or elapsed verification time were measured.

## Decision and rule location

The prototype records processed instructions, total/peak states, maximum states per instruction and code size separately. [Design Verification/Performance/Measurement](../../docs/design.md) owns the distinct objectives, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded claims. No product loop rule was installed.

## Notice it early

Compare the full statistic vector, remainder paths and final emitted loop body across caller masks. Cover all four remainders and zero/nonzero groups against native single-step work. Measure timing independently before asserting that smaller proof counters make execution faster.

## Related lessons

[Pairing](px2-loop-pairing.md), [odd-step placement](px2-paired-odd-placement.md), [caller bounds](px2-shared-call-loop-bounds.md), [byte equality](px2-paired-byte-equality.md).
