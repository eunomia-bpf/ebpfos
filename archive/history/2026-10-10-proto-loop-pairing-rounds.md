# Loop pairing — retained report

Commands retain their original repository working-directory context.

## Original README

# Pairing recurrence steps

**Question:** Does performing two recurrence steps per loop iteration,
with an odd final step, reduce stock verifier work or JIT size?

**Setup:** Eight programs: single/paired countdown × ascending masks
`[1,3,7,15,23,31,47,63]` or reversed masks × static/global linkage.
Eight branches select mask, mixed seed and result addition before one
shared call with two 64-bit scalar arguments. The callee masks count with
63 and repeats unsigned `x = x * 1664525 + 1013904223`. Single runs
`count` iterations; paired runs `count >> 1` iterations with two updates
each, then one update if count is odd. Noinline; automatic unrolling
disabled. The masks define toy semantics, not limits imposed on Linux work.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF; stock Linux 7.1.8 #10 in
one-vCPU KVM with 4 GiB. The C++ loader attaches to raw `sys_enter`, invokes
getpid and compares against a native single-step recurrence.

**Result:** All eight loads passed, each matching 4,096 native cases:
**32,768 total**. Each program covers 2,048 odd counts, 1,496 nonzero even
counts and 552 zero counts, including large raw counts/selectors and four
seeds. Input fields remain unchanged. IR/BPF retain one shared call;
caller bytes match across styles before relocation, static/global callee
pairs match, and loaded callee bytes equal emitted bytes.

| Mask assignment | Linkage | Processed instructions, single / paired | Total / peak states, single → paired | Max states/instruction, single / paired |
|---|---|---:|---:|---:|
| Ascending | Static | 509 / 330 | 24 / 20 → 22 / 22 | 5 / 5 |
| Ascending | Global | 442 / 259 | 14 / 14 → 11 / 11 | 4 / 3 |
| Descending | Static | 480 / 322 | 20 / 17 → 19 / 19 | 4 / 4 |
| Descending | Global | 442 / 259 | 14 / 14 → 11 / 11 | 4 / 3 |

Pairing grows the callee from 9 to 19 BPF slots, whole program from 71 to
81 emitted/translated slots and JIT size from 372 to 414 bytes. LLVM folds
the paired updates into `x * 2770643475625 + 1687669940693298`; the loop
loads two 64-bit constants and uses register multiply/add. The odd tail
keeps the original immediate operations. This measures grouping **and**
algebraic fusion, not just duplicated loop instructions.

All four globals report independent `recurrence` success; no limit reached
(processed limit 1,000,000). Complete level-one logs are 101/169 bytes for
static/global. Load return zero; saved errno 22 does not indicate failure.
Cycles, load time and internal callee visit counts were not measured.

**What it teaches:** This pairing lowers proof work while increasing code
size and static peak states. Fewer source iterations do not imply smaller
code; optimization and constant materialization matter. This is bounded
execution evidence, not a product lowering or WK gain;
[lesson](../lessons/px2-loop-pairing.md).

**Data:** [results.csv](../../experiments/proto/archive/loops/loop-pairing/results.csv) contains the eight measured verdicts,
counts, state statistics, JIT sizes, coverage and IR constants (under 1 MB).
`rc=0` means loaded; `global_linkage=1` means independently checked global.
**Raw path:** [results/proto-loop-pairing-20261010/](../../results/proto-loop-pairing-20261010)
contains ~4.4 MiB of compressed sources, IR, objects/disassembly, commands, full KVM
serial/archive and verifier logs, translated BPF, comparisons and audit.
Canonical image/library read in place; no whole-image compilation or load.
Original work files are retained until this analysis and CSV are pushed;
their compressed archive is retained afterward.

```sh
python3 experiments/proto/archive/loops/loop-pairing/run.py --out results/proto-loop-pairing-rerun
python3 experiments/proto/archive/loops/loop-pairing/extract.py --out results/proto-loop-pairing-rerun --csv experiments/proto/archive/loops/loop-pairing/results-rerun.csv
```

**Next question:** Does moving the odd step before the paired loop change
proof work or code size for this same pure recurrence?
