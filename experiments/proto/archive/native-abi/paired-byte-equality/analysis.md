# Equality retains the byte loop, with uneven proof cost

**Question:** Does `completed != pairs` instead of `< pairs` retain the
byte counter, and what does that do to stock verifier work?

**Setup:** Eight programs: unsigned 8/32-bit source counter × ascending
caller masks `[1,3,7,15,23,31,47,63]` or reversed masks × static/global
linkage. The only source change from [the preceding prototype](../paired-byte-up-counter/analysis.md)
is the comparison. One shared call takes two 64-bit scalars; the callee
masks count with 63, defines unsigned 32-bit `pairs = count >> 1`, and
counts from zero. Each iteration applies two unsigned 64-bit recurrence
steps; an odd tail applies one more. The bound is 0–31, so these source
comparisons perform equal work without counter wrap. These masks define
toy semantics, not Linux limits. Noinline; unrolling disabled.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader attaches to raw `sys_enter`, invokes
getpid, and compares against a native single-step recurrence.

**Result:** All eight loaded and matched **32,768 native cases** (4,096
each), including odd/even/zero counts, large raw inputs and four seeds.
Input fields remain unchanged. Stock proof statistics:

| Source counter | Linkage / caller masks | Processed instructions | Total / peak states | Maximum states/instruction |
|---|---|---:|---:|---:|
| u32 | Static / ascending | 330 | 22 / 22 | 5 |
| u32 | Static / descending | 322 | 19 / 19 | 4 |
| u32 | Global / either | 259 | 11 / 11 | 3 |
| u8 | Static / ascending | 569 | 24 / 22 | 5 |
| u8 | Static / descending | 13,077 | 199 / 186 | 4 |
| u8 | Global / either | 322 | 11 / 11 | 3 |

The byte counter **retains an i8 PHI and increment** in optimized IR;
the comparison bound is i64. BPF increments `w3`, copies to `r6`, masks
`r6 & 255`, and exits when `r2 == r6`. The carried value stays unmasked.
The u32 optimized IR counts upward, but emitted BPF instead decrements
`w2` and exits at zero. This observation does not identify the LLVM pass.

Byte versus u32: **22/19 callee slots, 84/81 emitted and translated
program slots, 427/408 JIT bytes**. Caller bytes match across source widths
before relocation; static/global callee pairs match; loaded callee bytes
match emitted. All four named globals verify independently. No limit
reached (processed limit 1,000,000); complete level-one logs 101–169 bytes.
Load success uses `rc=0`; saved errno 22 is stale. Cycles/time unmeasured.

**What it teaches:** A retained byte progress value and masked exit copy
can admit, unlike the earlier byte countdown. Admission does not mean
cheap proof: the reversed static caller uses 40.6× the u32 control's
processed instructions. Comparison, width and emitted loop direction
changed together; aggregate statistics do not explain individual pruning
choices. [Lesson](../../../../../archive/lessons/px2-paired-byte-equality.md).
No product change or WK admission gain.

**Data/raw:** [results.csv](results.csv), eight rows/2,467 bytes, includes
verdicts, proof counts, sizes, coverage, IR widths and emitted progress/tests.
[results/proto-paired-byte-equality-20261010/](../../../../../results/proto-paired-byte-equality-20261010):
~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
The initial extractor and its final reporting extension are both retained.
Originals retained until analysis/CSV push; compressed evidence retained
thereafter. Canonical inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/native-abi/paired-byte-equality/run.py --out results/proto-paired-byte-equality-NEW
python3 experiments/proto/archive/native-abi/paired-byte-equality/extract.py --out results/proto-paired-byte-equality-NEW --csv experiments/proto/archive/native-abi/paired-byte-equality/results.csv
```

**Next:** Does making the bound an unsigned byte too remove the masked-copy
cost while preserving the same 0–31 source work?
