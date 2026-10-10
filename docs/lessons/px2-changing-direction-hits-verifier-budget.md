# A counted circular walk exhausted verification work with a per-visit branch

The [PX2 changing-direction prototype](../../experiments/proto/bpf-loop-changing-direction/README.md)
captures a visit count masked to 0–255 and starts at ring index zero.
After each record call, it reads a command byte whose low bit chooses a
forward or backward circular step. Two ordinary C forms use a branch with
`(index ± 1) & 255`, or arithmetic `(index + 1 - 2 * reverse) & 255`.
Unsigned arithmetic and masking preserve the same wrap, indices and order.
The source already requests a bounded count; no arbitrary cap is added.

Clang 18.1.3/LLVM 18 BPF v3 keeps a 32-bit index and direction branch for the
first form. Its optimized IR selects increments one or 255, then masks the
sum. The arithmetic form narrows ring arithmetic to eight bits in IR;
BPF implements shift/mask/subtract/increment and masks the updated index
without a direction branch. Both retain separate 64-bit iteration counters,
one optimized IR switch and three conditional branches. ELF contains 65
versus 61 entry slots, 11 versus ten conditionals and eight direct calls.
Call layout/order also differs; this pair does not isolate one branch or
establish an individual verifier pruning cause. All ten LLVM stack frames
are zero. The same eight recurrence functions with volatile writes are shared.

One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. The stock
verifier rejects the branch form with load `rc=-7`, `errno=7` (E2BIG):

```text
BPF program is too large. Processed 1000001 insn
processed 1000001 insns (limit 1000000) max_states_per_insn 56 total_states 32349 peak_states 565 mark_read 0
```

The first reported limit is processed verification work, despite small
static text and no stack allocation. The arithmetic form admits with 61,081
processed instructions, 2,411 total states, 233 peak states and maximum 37
states per instruction. Its loaded closure has 653 slots and 3,868 JIT bytes;
the entry has 324 JIT bytes, ten conditionals and eight calls. Rejected code
has no public loaded/JIT measurements and no BPF execution. Its counters are
budget-stopped observations, not a completed proof's cost. No budget changes.

All 4,096 admitted arithmetic BPF checks and 8,192 separately run native C
checks match 4,096 single-step recurrence oracle cases. Both native source
forms are checked. Every visit count 0–255 runs with forward, backward,
alternating and pseudorandom command sequences, recurrence counts 0/112 and
dominant targets 0/7. Actual command bytes and input order are retained.
The oracle accumulates signed steps and masks only at record reads, with
positions bounded to ±255. Inputs, count and commands stay unchanged;
16 BPF and 32 native empty checks retain zero sum and all-ones observed.
Bounded snapshots do not prove every store, fault, concurrent command mutation
or Linux behavior. Native entries are each 279 bytes; no timing is measured.

A small bounded loop and correct native results do not establish affordable
stock verification. Changing direction every visit admits in the arithmetic
fixture while the source-equivalent branch fixture reaches the work budget.
Compiler arithmetic width, control flow and call layout must all be inspected
before generalizing the result. This is a prototype fact, not a product
lowering, kernel rewrite or WK gain. Circular starts, input layout and updates
also differ from the preceding prototype; cross-prototype counters cannot
isolate changing direction alone. [AGENTS.md](../../AGENTS.md) and
[design P3/P4/P6](../design.md) own current requirements.

The analysis cites raw `results/proto-bpf-loop-changing-direction-20261010/`,
retaining compressed KVM output, the complete 662,125-byte branch rejection
log, compiler IR, executed sources, admitted public code dumps and generated
work. Its adjacent 17 CSVs total 723,966 bytes, including both verdicts,
the rejection tail and every bounded match/input/order/command sequence.
All seven executed sources match the published snapshots.
