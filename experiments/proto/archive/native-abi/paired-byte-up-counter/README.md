# Counting upward widens the source byte counter

**Question:** Does counting upward to the same 0–31 pair bound avoid the
stock rejection seen with an 8-bit countdown?

**Setup:** Eight programs: source unsigned 8/32-bit counter × ascending
caller masks `[1,3,7,15,23,31,47,63]` or reversed masks × static/global
linkage. One shared call takes two 64-bit scalar arguments. The callee
masks count with 63, defines a 32-bit `pairs = count >> 1`, and counts from
zero with `completed < pairs`. Each iteration applies two unsigned
`x = x * 1664525 + 1013904223` updates; an odd tail applies one more.
Only the source counter type changes. It cannot wrap before this bound;
masks define toy semantics, not Linux limits. Noinline; unrolling disabled.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader invokes getpid with a raw `sys_enter`
program attached and compares against a native single-step recurrence.

**Result:** All eight loaded and matched **32,768 native cases** (4,096
each), covering odd/even/zero counts, large raw inputs and four seeds.
Input fields remain unchanged. Proof statistics match across source widths:

| Caller masks | Linkage | Processed instructions | Total / peak states | Maximum states/instruction |
|---|---|---:|---:|---:|
| Ascending | Static | 430 | 23 / 22 | 4 |
| Descending | Static | 382 | 17 / 17 | 4 |
| Either | Global | 245 | 11 / 11 | 2 |

LLVM **widens the byte-source counter and bound to i64**; u32 source
retains i32. Both emitted loops test the carried counter directly, without
`& 255`. Both have 19 callee slots and 81 emitted/translated program slots.
JIT sizes: **408 bytes for u32 source, 414 for u8 source**. Caller bytes
match across source widths before relocation; static/global callee pairs
match; loaded callee bytes match emitted. All four globals verify
independently; no limit reached (processed limit 1,000,000). Complete
level-one logs: 101/169 bytes for static/global. Cycles/time unmeasured.

**What it teaches:** The upward source loop admits after optimization
removes its byte-width progress value. This does not establish admission
of a retained 8-bit loop; [lesson](../../../../../archive/lessons/px2-paired-byte-counter.md#px2-paired-byte-up-counter).
No product compiler change/WK gain.

**Data/raw:** [results.csv](results.csv), eight rows/1,948 bytes, records
verdicts, counts, states, JIT sizes, coverage and IR widths/constants.
`style` denotes source width; `callee_phi_integer_types` records optimized IR.
[results/proto-paired-byte-up-counter-20261010/](../../../../../results/proto-paired-byte-up-counter-20261010):
~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Originals retained until analysis/CSV push; compressed evidence retained
thereafter. Canonical inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/native-abi/paired-byte-up-counter/run.py --out results/proto-paired-byte-up-counter-NEW
python3 experiments/proto/archive/native-abi/paired-byte-up-counter/extract.py --out results/proto-paired-byte-up-counter-NEW --csv experiments/proto/archive/native-abi/paired-byte-up-counter/results.csv
```

**Next:** Does `completed != pairs` instead of `< pairs` retain the byte
counter, and what does that do to stock proof work?
