# Paired counter width — retained report

Commands retain their original repository working-directory context.

## Original report

# A 32-bit counter in a paired recurrence loop

**Question:** Does narrowing only a paired-loop countdown counter reduce
code size or verifier work while keeping the arguments and recurrence 64-bit?

**Setup:** Eight programs: unsigned 32/64-bit local counter × ascending
caller masks `[1,3,7,15,23,31,47,63]` or reversed masks × static/global
linkage. Eight branches select mask, seed mixing and result addition before
one shared call with two 64-bit scalar arguments. The callee defines
`count = n & 63`, runs `count >> 1` pairs of unsigned
`x = x * 1664525 + 1013904223`, then one update if count is odd.
Only the local countdown changes type; its initial value is 0–31 and it
never decrements zero. The masks define toy semantics, not Linux limits.
Noinline; automatic unrolling disabled.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF; unchanged stock Linux 7.1.8
#10 in one-vCPU KVM with 4 GiB. The C++ loader invokes getpid with a raw
`sys_enter` program attached and compares against a native single-step loop.

**Result:** All eight loaded and matched **32,768 native cases** (4,096
each). Per program: 2,048 odd, 1,496 nonzero even and 552 zero counts,
including large raw counts/selectors and four seeds; input fields unchanged.

| Mask assignment | Linkage | Processed instructions, both widths | Total / peak states, both widths | Max states/instruction, both widths |
|---|---|---:|---:|---:|
| Ascending | Static | 330 | 22 / 22 | 5 |
| Ascending | Global | 259 | 11 / 11 | 3 |
| Descending | Static | 322 | 19 / 19 | 4 |
| Descending | Global | 259 | 11 / 11 | 3 |

Narrowing reduces JIT size **414→408 bytes**. Both widths retain 19 callee
BPF slots and 81 emitted/translated whole-program slots. Optimized IR
retains an i32 counter; emitted/loaded BPF uses 32-bit move, shift, mask,
zero tests and decrement for it. Arguments, recurrence and odd-tail
operations stay 64-bit. Both fuse paired updates into
`x * 2770643475625 + 1687669940693298`. Caller bytes match across widths
before relocation; static/global callee pairs match; loaded callee bytes
match emitted. All four globals verify independently. No limit reached
(processed limit 1,000,000); cycles and verification time were not measured.

**What it teaches:** A proven narrow counter can save native code bytes
without reducing BPF size or measured proof work, even with fused 64-bit
arithmetic around it. This establishes no speedup, general Linux narrowing
rule or WK admission gain; [lesson](../lessons/px2-loop-counter-width.md#px2-paired-counter-width).

**Data/raw:** [results.csv](../../experiments/proto/archive/native-abi/paired-counter-width/results.csv): eight verdicts, counts, states,
JIT sizes, coverage, IR widths and constants, 1,956 bytes.
`style=u32/u64` identifies counter width; `global_linkage=1` means independent
verification. [results/proto-paired-counter-width-20261010/](../../results/proto-paired-counter-width-20261010):
~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, full verifier logs, translated BPF, comparisons and audit.
The expanded CSV extractor is also saved as `extract.py-final.gz`.
Originals retained until analysis/CSV push; compressed evidence retained
afterward. Canonical image/library read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/native-abi/paired-counter-width/run.py --out results/proto-paired-counter-width-NEW
python3 experiments/proto/archive/native-abi/paired-counter-width/extract.py --out results/proto-paired-counter-width-NEW --csv experiments/proto/archive/native-abi/paired-counter-width/results.csv
```

**Next:** Does an 8-bit countdown introduce extra truncation instructions
or proof work compared with a 32-bit counter for the same 0–31 range?
