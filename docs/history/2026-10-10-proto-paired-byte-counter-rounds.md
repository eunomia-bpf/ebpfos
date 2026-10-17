# Paired byte counter — retained report

Commands retain their original repository working-directory context.

## Original report

# An 8-bit paired-loop counter loses stock admission

**Question:** Does an 8-bit countdown add truncation instructions or proof
work compared with a 32-bit counter for the same 0–31 range?

**Setup:** Eight programs: unsigned 8/32-bit counter × ascending caller
masks `[1,3,7,15,23,31,47,63]` or reversed masks × static/global linkage.
Eight branches select mask, seed mixing and result addition before one
shared call with two 64-bit scalar arguments. The callee defines
`count = n & 63`, runs `count >> 1` pairs of unsigned
`x = x * 1664525 + 1013904223`, then one update if count is odd.
Only the counter changes type; it starts at 0–31 and never decrements zero.
Masks define toy semantics, not Linux limits. Noinline; unrolling disabled.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF; unchanged stock Linux 7.1.8
#10 in one-vCPU/4-GiB KVM. The C++ loader invokes getpid with a raw
`sys_enter` program attached and compares against a native single-step loop.

**Result:** Four u32 controls loaded and matched **16,384 native cases**
(4,096 each), covering odd/even/zero counts, large raw inputs and four seeds;
input fields unchanged. **All four u8 programs failed** with
`The sequence of 8193 jumps is too complex.` No u8 execution/JIT size obtained.

| Mask assignment | Linkage | Processed instructions, u32 / u8 | Total / peak states, u32 → u8 | Maximum states/instruction, u32 / u8 |
|---|---|---:|---:|---:|
| Ascending | Static | 330 / 386,747 | 22 / 22 → 5,532 / 5,531 | 5 / 4 |
| Ascending | Global | 259 / 120,257 | 11 / 11 → 1,724 / 1,724 | 3 / 4 |
| Descending | Static | 322 / 150,176 | 19 / 19 → 2,148 / 2,148 | 4 / 4 |
| Descending | Global | 259 / 120,257 | 11 / 11 → 1,724 / 1,724 | 3 / 4 |

LLVM retains the i8 counter. BPF adds `w5 = w2; w5 &= 255` before testing
zero: callee slots grow 19→21, emitted program slots 81→83. Arguments and
recurrence stay 64-bit; caller bytes match across widths before relocation.
Loaded u32 callee bytes match emitted; both u32 globals verify independently.
Controls have 81 translated slots/408 JIT bytes. The stock pending-path
limit (8,192) is reached before 1,000,000 processed instructions.

Initial u8 loads return ENOSPC with saturated 8-MiB logs. Reloading only
those four unchanged objects with stock statistics-only logging returns
E2BIG, identical proof counts and complete 196–261-byte logs. Static logs
also contain an earlier argument-type warning; CSV records both it and
the terminal error. Single retry verification times are observations,
not a benchmark; cycles were unmeasured.

**What it teaches:** Narrower integers can enlarge code and lose admission.
Traces show wrapped carried-counter ranges while the exit test refines a
masked copy, supporting loss of their useful relation. Source bounds alone
do not keep the generated proof bounded;
[lesson](../lessons/px2-paired-byte-counter.md). No product change/WK gain.

**Data/raw:** [results.csv](../../experiments/proto/archive/native-abi/paired-byte-counter/results.csv), eight rows/3,425 bytes: both
attempts, proof counts, timings and coverage. Unavailable translated/JIT
sizes and named checks lost to log saturation are blank.
[results/proto-paired-byte-counter-20261010/](../../results/proto-paired-byte-counter-20261010):
~11.7 MiB compressed sources, commands, IR, objects/disassembly, both KVM
serials/archives, initial log tails, complete retry logs, translated controls
and comparisons. Expanded extractor: `extract.py-final.gz`. Originals
retained until analysis/CSV push; compressed evidence retained thereafter.
Canonical inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/native-abi/paired-byte-counter/run.py --out results/proto-paired-byte-counter-NEW
python3 experiments/proto/archive/native-abi/paired-byte-counter/retry-stats.py --out results/proto-paired-byte-counter-NEW
python3 experiments/proto/archive/native-abi/paired-byte-counter/extract.py --out results/proto-paired-byte-counter-NEW --csv experiments/proto/archive/native-abi/paired-byte-counter/results.csv
```

**Next:** Does a byte counter counting upward to the same bound retain
proof progress, or reproduce the masked-copy problem?
