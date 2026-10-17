# Paired odd placement — retained report

Commands retain their original repository working-directory context.

## Original report

# Odd recurrence step before or after the paired loop

**Question:** Does moving the odd step before a paired loop change stock
verifier work or generated code size while preserving the result?

**Setup:** Eight programs: odd step before/after × ascending caller masks
`[1,3,7,15,23,31,47,63]` or reversed masks × static/global linkage.
Eight branches select mask, seed mixing and result addition before one
shared call with two 64-bit scalar arguments. The callee defines
`count = n & 63` and repeats unsigned `x = x * 1664525 + 1013904223`:
`count >> 1` iterations with two updates each, plus one if count is odd.
Moving that update preserves this pure recurrence. The masks define toy
semantics, not Linux limits. Noinline; automatic unrolling disabled.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF; unchanged stock Linux 7.1.8
#10 in one-vCPU KVM with 4 GiB. The C++ loader invokes getpid with a raw
`sys_enter` program attached and compares against a native single-step loop.

**Result:** All eight loaded and matched **32,768 native cases** (4,096
each). Per program: 2,048 odd, 1,496 nonzero even and 552 zero counts,
including large raw counts/selectors and four seeds; input fields unchanged.

| Mask assignment | Linkage | Processed instructions, after / before | Total / peak states, after → before | Max states/instruction, after / before |
|---|---|---:|---:|---:|
| Ascending | Static | 330 / 356 | 22 / 22 → 24 / 23 | 5 / 4 |
| Ascending | Global | 259 / 259 | 11 / 11 → 12 / 12 | 3 / 3 |
| Descending | Static | 322 / 315 | 19 / 19 → 19 / 17 | 4 / 4 |
| Descending | Global | 259 / 259 | 11 / 11 → 12 / 12 | 3 / 3 |

Every callee has 19 BPF slots; every program has 81 emitted/translated
slots and 414 JIT bytes. Caller bytes match across placements before
relocation; static/global callee pairs match; loaded callee bytes match
emitted bytes. Placement changes callee ordering/registers. Both fold
paired updates into `x * 2770643475625 + 1687669940693298`, loading two
64-bit constants. All four globals verify independently; no limit reached
(processed limit 1,000,000). Cycles and verification time were not measured.

**What it teaches:** Equal work and code size can have different proof
costs. Moving this branch increased static work for one caller arrangement
and decreased it for the other; aggregate logs do not identify the exact
pruning cause. No general rule for reordering effectful Linux loops or WK
admission gain; [lesson](../lessons/px2-paired-odd-placement.md).

**Data/raw:** [results.csv](../../experiments/proto/archive/native-abi/paired-odd-placement/results.csv): eight verdicts, counts, states,
JIT sizes, coverage and IR constants, 1,808 bytes. `head` means before,
`tail` after; `global_linkage=1` means independent global verification.
[results/proto-paired-odd-placement-20261010/](../../results/proto-paired-odd-placement-20261010):
~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, full verifier logs, translated BPF, comparisons and audit.
Originals retained until analysis/CSV push; compressed evidence retained
afterward. Canonical image/library read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/native-abi/paired-odd-placement/run.py --out results/proto-paired-odd-placement-NEW
python3 experiments/proto/archive/native-abi/paired-odd-placement/extract.py --out results/proto-paired-odd-placement-NEW --csv experiments/proto/archive/native-abi/paired-odd-placement/results.csv
```

**Next:** Does a 32-bit paired-loop counter change code size or proof work
while preserving both 64-bit scalar arguments and recurrence?
