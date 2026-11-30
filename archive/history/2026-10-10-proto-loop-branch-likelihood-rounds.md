# Loop branch likelihood — retained report

Commands retain their original repository working-directory context.

## Original README

# Branch likelihood on a bounded countdown

**Question:** Do ordinary branch-likelihood hints change the countdown's
emitted branches, stock verifier work or JIT size?

**Setup:** Twelve programs: no hint / `__builtin_expect(remaining != 0, 1)` /
`__builtin_expect(remaining != 0, 0)` × ascending masks
`[1,3,7,15,23,31,47,63]` or reversed masks × static/global linkage.
Eight branches select mask, mixed seed and result addition before one
shared call with two 64-bit scalar arguments. The callee masks count with
63, then counts down while repeating unsigned
`x = x * 1664525 + 1013904223`; noinline, unrolling disabled. Hints do not
change the condition's value. Masks define the toy operation, not Linux
work limits. Native C++ uses the equivalent increasing-counter recurrence.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF; stock Linux 7.1.8 #10 in
one-vCPU KVM with 4 GiB. Raw `sys_enter` attachment, execution through getpid.

**Result:** Twelve loads passed, each matching 4,096 native cases:
**49,152 total**. Every object has 71 emitted/translated slots, a nine-slot
callee and 372 JIT bytes. Within each mask/linkage combination, caller
bytes before relocation and callee bytes are identical across hints.
Static/global callee pairs match; loaded callee bytes match emitted.
All keep the conditional zero exit plus unconditional backedge seen in
the [direction prototype](../../experiments/proto/archive/loops/loop-counter-direction/analysis.md).

Hints remain in optimized IR. Both branch tests compare remaining count
with zero: true exits, false enters/continues. Likely-continuation weights
are `(1,127)` at entry and `(127,255873)` inside the loop; unlikely weights
are `(1999,1)` and **`(1,0)`**. No-hint IR has no branch-profile metadata.
Each unlikely program has **2,992 matching cases with count > 1**; a zero
profile weight did not remove required continuation.

| Mask assignment | Linkage | Processed instructions, every hint | Total / peak states | Max states/instruction |
|---|---|---:|---:|---:|
| Ascending | Static | 509 | 24 / 20 | 5 |
| Ascending | Global | 442 | 14 / 14 | 4 |
| Descending | Static | 480 | 20 / 17 | 4 |
| Descending | Global | 442 | 14 / 14 | 4 |

All six globals report independent `recurrence` success. No limit reached;
processed limit is 1,000,000. Complete level-one logs are 101/169 bytes for
static/global. Load return zero; retained errno 22 is not load failure.
Inputs cover all branches, counts 0–63 and large raw counts with those low
bits, four seeds and large selectors; input fields remain unchanged.
Cycles and load time unmeasured; execution checks are bounded.

**What it teaches:** Retained likelihood metadata did not change code or
proof work for these fixtures. A prediction, including a zero-weight edge,
is not a source bound or permission to omit Linux work. This establishes
neither a product rule nor a WK admission gain;
[lesson](../lessons/px2-loop-branch-likelihood.md).

**Raw path:** [results/proto-loop-branch-likelihood-20261010/](../../results/proto-loop-branch-likelihood-20261010)
(~3.2 MiB, compressed): sources, IR/profile metadata, objects/disassembly,
build commands, full KVM serial/archive and verifier logs, translated BPF,
native comparisons, byte comparisons and audit. Canonical image/library
read in place; no whole-image compilation or load.

```sh
python3 experiments/proto/archive/loops/loop-branch-likelihood/run.py --out results/proto-loop-branch-likelihood-rerun
```

**Next question:** For the same recurrence, does pairing two iterations per
loop reduce verifier work or JIT size after handling the odd remainder?
